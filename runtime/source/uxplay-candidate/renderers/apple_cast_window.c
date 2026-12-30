/* Windows video host for the Apple Cast frontend. */
#include <windows.h>
#include <math.h>
#include "apple_cast_corners.h"
#include <stdio.h>
#include <string.h>
#include <stdbool.h>
#include <gst/gst.h>
#include <gst/video/video.h>

#define APP_VIDEO_SIZE (WM_APP + 1)
#define APP_VIDEO_PAUSE (WM_APP + 2)
#define APP_VIDEO_COMPOSITION (WM_APP + 3)
#define APP_VIDEO_REFRESH (WM_APP + 4)
#define APP_VIDEO_FULLSCREEN (WM_APP + 5)
#define APP_VIDEO_RESUME (WM_APP + 6)
#define APP_VIDEO_SERVICE_STOPPED (WM_APP + 7)
#define APP_VIDEO_STREAM_ENDED (WM_APP + 8)
#define APP_VIDEO_TOGGLE_TOPMOST (WM_APP + 9)
#define APP_VIDEO_CORNERS (WM_APP + 10)

enum { CORNERS_DEFAULT, CORNERS_IPHONE, CORNERS_AUTO };
static int corner_mode;
static gboolean iphone_corners;

bool apple_cast_composition_attach(HWND hwnd, void *source);
void apple_cast_composition_resize(int width, int height);
void apple_cast_composition_opacity(float opacity);
void apple_cast_composition_set_corners(bool iphone);
void apple_cast_swapchain_retain(void *source);
void apple_cast_swapchain_release(void *source);
bool apple_cast_swapchain_matches(void *source, guint width, guint height);
static gboolean composition_video;
static gint composition_requested;
static gint viewport;
static gint pending_resume;
#define CLOSE_SIZE 34
#define MAX_CONTROL_SIZE 128
#define CLOSE_INSET 14

static HWND host;
enum VideoControl { CONTROL_CLOSE, CONTROL_MINIMIZE, CONTROL_FULLSCREEN, CONTROL_PIN, CONTROL_COUNT };
static HWND controls[CONTROL_COUNT];
/* Keep the legacy buttons only as a fallback when the compositor is unavailable. */
BOOL apple_capsule_create(HWND hwnd, UINT fullscreen_message, UINT pin_message);
void apple_capsule_layout(HWND hwnd, BOOL fullscreen, BOOL pinned, BOOL iphone);
void apple_capsule_pointer(HWND source, BOOL leaving);
BOOL apple_capsule_hit(LPARAM screen_point);
void apple_capsule_tap(void);
void apple_capsule_hide(void);
void apple_capsule_destroy(void);
static gboolean capsule;
static gboolean was_minimized;
static gboolean layout_pending;

static void hide_controls(void) {
    if (capsule) { apple_capsule_hide(); return; }
    for (int i = 0; i < CONTROL_COUNT; i++) ShowWindow(controls[i], SW_HIDE);
}
static HWND fullscreen_background;
static gboolean fullscreen;
static gboolean pinned;
static ULONGLONG controls_reveal_until, controls_last_tick;
static double controls_position, controls_velocity;
static RECT restored_bounds;
static int restored_source_width, restored_source_height;
static gsize initialized;
static int last_width;
static int last_height;
#define DEFAULT_VIDEO_WIDTH 1200
static int initial_width = DEFAULT_VIDEO_WIDTH, initial_height;
static gboolean custom_size;
static enum Animation { ANIM_NONE, ANIM_OPEN, ANIM_CLOSE } phase;
static ULONGLONG animation_start;
static gboolean reduce_motion;
static gboolean stop_after_close;
static gboolean paused;
static gint service_stop_requested, close_animation_done;
static void sync_capsule(void) {
    if (!capsule || stop_after_close || phase != ANIM_NONE || !IsWindowVisible(host) || IsIconic(host)) return;
    apple_capsule_layout(host, fullscreen, pinned, iphone_corners);
}
static void reveal_controls(void) {
    if (capsule) apple_capsule_tap();
    else controls_reveal_until = GetTickCount64() + 2200;
}
/* Premultiplied coverage keeps the circle and its symbol smooth over any video. */
static DWORD control_pixel(int x, int y, int diameter, gboolean hovered, enum VideoControl control) {
    unsigned count = 0, white = 0;
    for (int row = 0; row < 4; row++) {
        for (int col = 0; col < 4; col++) {
            double u = (x + (col + 0.5) / 4) * CLOSE_SIZE / diameter - CLOSE_SIZE / 2.0;
            double v = (y + (row + 0.5) / 4) * CLOSE_SIZE / diameter - CLOSE_SIZE / 2.0;
            if (u * u + v * v > CLOSE_SIZE * CLOSE_SIZE / 4.0) continue;
            count++;
            if (control == CONTROL_CLOSE) {
                if (fabs(u) <= 6.5 && fabs(v) <= 6.5 &&
                    MIN(fabs(u - v), fabs(u + v)) <= 2.2) white++;
            } else if (control == CONTROL_MINIMIZE) {
                if (fabs(u) <= 7.0 && fabs(v) <= 1.3) white++;
            } else if (control == CONTROL_PIN) {
                double stem_width = 3.0 + (v + 4.0) * 0.4;
                if ((v >= -7.5 && v <= -5.0 && fabs(u) <= 5.5) ||
                    (v > -5.0 && v < 1.0 && fabs(u) <= stem_width) ||
                    (v >= 1.0 && v <= 3.2 && fabs(u) <= 6.0) ||
                    (v > 3.2 && v <= 8.0 && fabs(u) <= 1.3)) white++;
            } else {
                double extent = MAX(fabs(u), fabs(v));
                if (extent >= 4.3 && extent <= 7.3 && MIN(fabs(u), fabs(v)) >= 2.4) white++;
            }
        }
    }
    gboolean is_close = control == CONTROL_CLOSE;
    gboolean active_pin = control == CONTROL_PIN && pinned;
    unsigned fill = count - white;
    unsigned r = (fill * (hovered ? (is_close ? 188 : 43) : 35) + white * (active_pin ? 105 : 255) + 8) / 16;
    unsigned g = (fill * (hovered ? (is_close ? 38 : 95) : 42) + white * 255 + 8) / 16;
    unsigned b = (fill * (hovered ? (is_close ? 47 : 155) : 54) + white * (active_pin ? 159 : 255) + 8) / 16;
    return (((count * 255 + 8) / 16) << 24) | (r << 16) | (g << 8) | b;
}

static gboolean paint_control(HWND hwnd, gboolean hovered, enum VideoControl control, BYTE opacity, int diameter) {
    static HDC dc;
    static HBITMAP bitmap;
    static DWORD *pixels;
    static DWORD cache[CONTROL_COUNT][4][MAX_CONTROL_SIZE * MAX_CONTROL_SIZE];
    static int cached_size[CONTROL_COUNT][4];
    if (!dc) {
        BITMAPINFO dib = { .bmiHeader = {
            .biSize = sizeof(BITMAPINFOHEADER), .biWidth = MAX_CONTROL_SIZE, .biHeight = -MAX_CONTROL_SIZE,
            .biPlanes = 1, .biBitCount = 32, .biCompression = BI_RGB
        }};
        dc = CreateCompatibleDC(NULL);
        if (!dc) return FALSE;
        bitmap = CreateDIBSection(dc, &dib, DIB_RGB_COLORS, (void **) &pixels, NULL, 0);
        if (!bitmap) {
            DeleteDC(dc);
            dc = NULL;
            return FALSE;
        }
        SelectObject(dc, bitmap);
    }

    int variant = (hovered ? 1 : 0) + (control == CONTROL_PIN && pinned ? 2 : 0);
    DWORD *image = cache[control][variant];
    if (cached_size[control][variant] != diameter) {
        for (int y = 0; y < diameter; y++)
            for (int x = 0; x < diameter; x++)
                image[y * diameter + x] = control_pixel(x, y, diameter, hovered, control);
        cached_size[control][variant] = diameter;
    }
    for (int y = 0; y < diameter; ++y)
        memcpy(pixels + y * MAX_CONTROL_SIZE, image + y * diameter, diameter * sizeof(DWORD));
    SIZE size = { diameter, diameter };
    POINT origin = { 0, 0 };
    BLENDFUNCTION blend = { AC_SRC_OVER, 0, opacity, AC_SRC_ALPHA };
    return UpdateLayeredWindow(hwnd, NULL, NULL, &size, dc, &origin, 0, &blend, ULW_ALPHA) != FALSE;
}

static LRESULT CALLBACK control_proc(HWND hwnd, UINT message, WPARAM wparam, LPARAM lparam) {
    switch (message) {
    case WM_LBUTTONUP:
        if (hwnd == controls[CONTROL_PIN])
            PostMessageW(host, APP_VIDEO_TOGGLE_TOPMOST, 0, 0);
        else if (hwnd == controls[CONTROL_MINIMIZE])
            PostMessageW(host, WM_SYSCOMMAND, SC_MINIMIZE, 0);
        else
            PostMessageW(host, hwnd == controls[CONTROL_FULLSCREEN] ? APP_VIDEO_FULLSCREEN : WM_CLOSE, 0, 0);
        return 0;
    case WM_MOUSEACTIVATE:
        return MA_NOACTIVATE;
    }
    return DefWindowProcW(hwnd, message, wparam, lparam);
}

enum { DRAG_NONE, DRAG_MOVE, DRAG_NW, DRAG_NE, DRAG_SW, DRAG_SE };
#define DRAG_CORNER 30

static HWND drag_surface;
static int drag_action;
static gboolean drag_started, drag_show_controls;
static void update_controls(HWND hwnd, POINT cursor, HWND under_cursor);
static POINT drag_origin;
static RECT drag_bounds;

static HRGN corner_region(int w, int h) {
    enum { steps = 48 };
    POINT points[4 * (steps + 1)];
    int count = 0;
    const double radius = apple_cast_corner_extent(w,h);
    for (int side = 0; side < 4; ++side) {
        for (int i = 0; i <= steps; ++i) {
            const double angle = (side + (double)i / steps) * G_PI_2;
            double x = cos(angle), y = sin(angle);
            x = copysign(pow(fabs(x), 2 / APPLE_CAST_CORNER_EXPONENT), x);
            y = copysign(pow(fabs(y), 2 / APPLE_CAST_CORNER_EXPONENT), y);
            points[count].x = lround((side == 0 || side == 3 ? w-radius : radius) + radius*x);
            points[count++].y = lround((side < 2 ? h-radius : radius) + radius*y);
        }
    }
    return CreatePolygonRgn(points, count, WINDING);
}

static void apply_corner_region(HWND hwnd, int w, int h) {
    const int diameter = MIN(52, MIN(w, h) / 5);
    HRGN region = iphone_corners ? corner_region(w, h) :
        CreateRoundRectRgn(0, 0, w + 1, h + 1, diameter, diameter);
    if (region && !SetWindowRgn(hwnd, region, TRUE)) DeleteObject(region);
}

static void update_drag_surface(int x, int y, int w, int h) {
    if (!drag_surface || phase != ANIM_NONE || fullscreen || IsIconic(host)) return;
    apply_corner_region(drag_surface, w, h);
    SetWindowPos(drag_surface, NULL, x, y, w, h, SWP_NOZORDER | SWP_NOACTIVATE | SWP_SHOWWINDOW);
}

static void publish_viewport(int width, int height) {
    if (width > 0 && width <= 16384 && height > 0 && height <= 16384)
        g_atomic_int_set(&viewport, (width << 16) | height);
}

static gboolean use_iphone_corners(HWND hwnd) {
    return corner_mode == CORNERS_IPHONE ||
        (corner_mode == CORNERS_AUTO &&
         !((fullscreen || IsZoomed(hwnd)) && last_width > last_height));
}

static void update_corner_mode(HWND hwnd) {
    iphone_corners = use_iphone_corners(hwnd);
    apple_cast_composition_set_corners(iphone_corners);
}

static void set_video_rect(HWND hwnd, int x, int y, int w, int h) {
    update_corner_mode(hwnd);
    if ((!fullscreen || corner_mode == CORNERS_AUTO) && !composition_video) {
        apply_corner_region(hwnd, w, h);
    } else if (!composition_video) {
        SetWindowRgn(hwnd, NULL, TRUE);
    }
    UINT flags = SWP_NOACTIVATE | SWP_SHOWWINDOW;
    if (IsWindowVisible(hwnd)) flags |= SWP_NOZORDER;
    SetWindowPos(hwnd, HWND_TOP, x, y, w, h, flags);
    update_drag_surface(x, y, w, h);
    sync_capsule();
    /* The streaming thread uses the newest dimensions once per incoming frame.
     * A drag updates the viewport without waiting for mouse release. */
    // Opening animates opacity only. Publish the actual target size immediately.
    if (phase != ANIM_CLOSE && !stop_after_close) publish_viewport(w, h);
    if (composition_video) apple_cast_composition_resize(w, h);
}

static int video_hit(RECT bounds, POINT point) {
    int corner = MIN(DRAG_CORNER, MIN(bounds.right - bounds.left, bounds.bottom - bounds.top) / 3);
    gboolean left = point.x - bounds.left < corner;
    gboolean right = bounds.right - point.x <= corner;
    if (point.y - bounds.top < corner) {
        if (left) return DRAG_NW;
        if (right) return DRAG_NE;
    }
    if (bounds.bottom - point.y <= corner) {
        if (left) return DRAG_SW;
        if (right) return DRAG_SE;
    }
    return PtInRect(&bounds, point) ? DRAG_MOVE : DRAG_NONE;
}

static RECT gesture_rect(RECT bounds, int action, LONG dx, LONG dy) {
    if (action == DRAG_MOVE) {
        OffsetRect(&bounds, dx, dy);
        return bounds;
    }
    int width = bounds.right - bounds.left, height = bounds.bottom - bounds.top;
    BOOL west = action == DRAG_NW || action == DRAG_SW;
    BOOL north = action == DRAG_NW || action == DRAG_NE;
    double ratio = (double) width / height;
    double horizontal = west ? -dx : dx;
    double vertical = north ? -dy : dy;
    /* Project mouse movement onto the diagonal. The opposite corner stays fixed. */
    double delta = (horizontal * ratio + vertical) / (ratio * ratio + 1.0);
    int minimum = MAX(200, (int) ceil(200.0 / ratio));
    int next_h = MAX(minimum, (int) (height + delta + 0.5));
    int next_w = MAX(1, (int) (next_h * ratio + 0.5));
    if (west) bounds.left = bounds.right - next_w;
    else bounds.right = bounds.left + next_w;
    if (north) bounds.top = bounds.bottom - next_h;
    else bounds.bottom = bounds.top + next_h;
    return bounds;
}

static LRESULT CALLBACK drag_proc(HWND hwnd, UINT message, WPARAM wparam, LPARAM lparam) {
    POINT cursor;
    RECT bounds;
    switch (message) {
    case WM_MOUSEACTIVATE:
        // Activating this full-size popup raises it above the controls.
        // Activate the picture instead, and still deliver the original press.
        if (capsule) {
            if (GetForegroundWindow() != host) SetForegroundWindow(host);
            return MA_NOACTIVATE;
        }
        break;
    case WM_NCHITTEST:
        if (capsule && !drag_action && apple_capsule_hit(lparam)) return HTTRANSPARENT;
        break;
    case WM_SETCURSOR: {
        if (!GetCursorPos(&cursor) || !GetWindowRect(host, &bounds)) break;
        int action = drag_action ? drag_action : video_hit(bounds, cursor);
        UINT shape = 32512;
        if (action == DRAG_NW || action == DRAG_SE) shape = 32642;
        if (action == DRAG_NE || action == DRAG_SW) shape = 32643;
        SetCursor(LoadCursorW(NULL, MAKEINTRESOURCEW(shape)));
        return TRUE;
    }
    case WM_LBUTTONDOWN:
        if (GetCursorPos(&drag_origin) && GetWindowRect(host, &drag_bounds)) {
            drag_started = FALSE;
            drag_action = video_hit(drag_bounds, drag_origin);
            if (drag_action) SetCapture(hwnd);
        }
        return 0;
    case WM_MOUSELEAVE:
        if (capsule) apple_capsule_pointer(hwnd, TRUE);
        break;
    case WM_MOUSEMOVE:
        if (capsule && !drag_action) apple_capsule_pointer(hwnd, FALSE);
        if (drag_action && GetCapture() == hwnd && GetCursorPos(&cursor)) {
            LONG dx = cursor.x - drag_origin.x, dy = cursor.y - drag_origin.y;
            if (!drag_started) {
                if (fabs(dx) < GetSystemMetrics(SM_CXDRAG) && fabs(dy) < GetSystemMetrics(SM_CYDRAG)) return 0;
                drag_started = TRUE;
                drag_show_controls = controls_position > 0.0;
                controls_reveal_until = 0;
            }
            bounds = gesture_rect(drag_bounds, drag_action, dx, dy);
            if (drag_action == DRAG_MOVE) {
                SetWindowPos(host, NULL, bounds.left, bounds.top, 0, 0,
                    SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE);
                SetWindowPos(hwnd, NULL, bounds.left, bounds.top, 0, 0,
                    SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE);
            } else {
                set_video_rect(host, bounds.left, bounds.top, bounds.right - bounds.left, bounds.bottom - bounds.top);
            }
            if (!capsule) update_controls(host, cursor, WindowFromPoint(cursor));
            else if (drag_action == DRAG_MOVE) sync_capsule();
        }
        return 0;
    case WM_LBUTTONUP:
        if (drag_action && !drag_started && GetCapture() == hwnd)
            reveal_controls();
        if (GetCapture() == hwnd) ReleaseCapture();
        drag_action = DRAG_NONE;
        return 0;
    case WM_CANCELMODE:
        if (GetCapture() == hwnd) ReleaseCapture();
        drag_action = DRAG_NONE;
        return 0;
    case WM_CAPTURECHANGED:
        if (drag_started && drag_action >= DRAG_NW && GetClientRect(host, &bounds)) {
            initial_width = bounds.right;
            initial_height = bounds.bottom;
            custom_size = TRUE;
            publish_viewport(bounds.right, bounds.bottom);
            g_print("Apple Cast window: %ld x %ld pixels\n", bounds.right, bounds.bottom);
        }
        drag_action = DRAG_NONE;
        return 0;
    }
    return DefWindowProcW(hwnd, message, wparam, lparam);
}


static void show_rect(HWND hwnd, RECT rect) {
    set_video_rect(hwnd, rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top);
}

static void finish_hide(HWND hwnd) {
    if (capsule) KillTimer(hwnd, 1);
    fullscreen = FALSE;
    was_minimized = layout_pending = FALSE;
    paused = FALSE;
    g_atomic_int_set(&pending_resume, 0);
    ShowWindow(fullscreen_background, SW_HIDE);
    hide_controls();
    ShowWindow(drag_surface, SW_HIDE);
    phase = ANIM_NONE;
    last_width = last_height = 0;
    g_atomic_int_set(&viewport, 0);
    ShowWindow(hwnd, SW_HIDE);
    g_atomic_int_set(&close_animation_done, 1);
}

static void begin_fade(enum Animation next) {
    hide_controls();
    ShowWindow(drag_surface, SW_HIDE);
    phase = next;
    if (capsule) SetTimer(host, 1, 16, NULL);
    animation_start = GetTickCount64();
}

static void animation_frame(HWND hwnd) {
    double elapsed = (double) (GetTickCount64() - animation_start);
    double t = MIN(1.0, elapsed / (phase == ANIM_OPEN ? 180.0 : 150.0));
    double eased = t * t * (3 - 2 * t);
    apple_cast_composition_opacity((float) (phase == ANIM_OPEN ? eased : 1 - eased));
    if (t < 1.0) return;
    if (capsule) KillTimer(hwnd, 1);
    if (phase == ANIM_CLOSE) {
        finish_hide(hwnd);
    } else {
        phase = ANIM_NONE;
        RECT rect;
        if (GetWindowRect(hwnd, &rect))
            update_drag_surface(rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top);
        sync_capsule();
    }
}
static void layout_fullscreen(HWND hwnd) {
    MONITORINFO monitor = { .cbSize = sizeof(MONITORINFO) };
    if (!GetMonitorInfoW(MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST), &monitor)) return;
    RECT screen = monitor.rcMonitor;
    int w = screen.right - screen.left, h = screen.bottom - screen.top;
    double factor = MIN((double) w / last_width, (double) h / last_height);
    int video_w = (int) lround(last_width * factor), video_h = (int) lround(last_height * factor);
    set_video_rect(hwnd, screen.left + (w - video_w) / 2, screen.top + (h - video_h) / 2, video_w, video_h);
    SetWindowPos(fullscreen_background, pinned ? HWND_TOPMOST : HWND_NOTOPMOST,
        0, 0, 0, 0, SWP_NOACTIVATE | SWP_NOMOVE | SWP_NOSIZE);
    SetWindowPos(fullscreen_background, hwnd, screen.left, screen.top, w, h, SWP_NOACTIVATE | SWP_SHOWWINDOW);
}

static RECT windowed_bounds_for_source(void) {
    RECT bounds = restored_bounds;
    gboolean default_portrait = !custom_size && last_width < last_height;
    if (!default_portrait && (gint64) restored_source_width * last_height ==
        (gint64) restored_source_height * last_width) return bounds;

    MONITORINFO monitor = { .cbSize = sizeof(MONITORINFO) };
    if (!GetMonitorInfoW(MonitorFromRect(&bounds, MONITOR_DEFAULTTONEAREST), &monitor)) return bounds;
    RECT work = monitor.rcWork;
    int width = bounds.right - bounds.left;
    int height = bounds.bottom - bounds.top;
    if (default_portrait) {
        width = work.right - work.left;
        height = initial_height ? MIN(initial_height, work.bottom - work.top) : work.bottom - work.top;
    } else if ((width > height) != (last_width > last_height)) {
        int previous_width = width;
        width = height;
        height = previous_width;
    }
    width = MIN(width, work.right - work.left);
    height = MIN(height, work.bottom - work.top);
    double scale = MIN((double) width / last_width, (double) height / last_height);
    width = MAX(1, (int) lround(last_width * scale));
    height = MAX(1, (int) lround(last_height * scale));
    int x = CLAMP((bounds.left + bounds.right - width) / 2, work.left, work.right - width);
    int y = CLAMP((bounds.top + bounds.bottom - height) / 2, work.top, work.bottom - height);
    return (RECT) { x, y, x + width, y + height };
}

static void toggle_fullscreen(HWND hwnd) {
    if (!IsWindowVisible(hwnd) || IsIconic(hwnd) || phase != ANIM_NONE || !last_width || !last_height) return;
    fullscreen = !fullscreen;
    if (fullscreen) {
        GetWindowRect(hwnd, &restored_bounds);
        restored_source_width = last_width;
        restored_source_height = last_height;
        ShowWindow(drag_surface, SW_HIDE);
        layout_fullscreen(hwnd);
    } else {
        ShowWindow(fullscreen_background, SW_HIDE);
        show_rect(hwnd, windowed_bounds_for_source());
    }
    if (!capsule) SetWindowTextW(controls[CONTROL_FULLSCREEN], fullscreen ? L"Exit fullscreen" : L"Fullscreen");
}


static void begin_hide(HWND hwnd) {
    ShowWindow(fullscreen_background, SW_HIDE);
    if (GetCapture() == drag_surface) ReleaseCapture();
    drag_action = DRAG_NONE;
    if (!IsWindowVisible(hwnd) || IsIconic(hwnd) || reduce_motion || !composition_video) {
        finish_hide(hwnd);
    } else {
        begin_fade(ANIM_CLOSE);
    }
}
static void layout_video(HWND hwnd, int width, int height) {
    if (width <= 0 || height <= 0) return;
    if (IsIconic(hwnd)) {
        layout_pending = TRUE;
        return;
    }
    if (fullscreen && phase != ANIM_CLOSE) {
        layout_fullscreen(hwnd);
        return;
    }
    RECT previous;
    GetWindowRect(hwnd, &previous);
    POINT point = { (previous.left + previous.right) / 2, (previous.top + previous.bottom) / 2 };
    gboolean opening = !IsWindowVisible(hwnd) || phase == ANIM_CLOSE;
    if (opening) fullscreen = FALSE;
    MONITORINFO monitor = { .cbSize = sizeof(MONITORINFO) };
    if (!GetMonitorInfoW(MonitorFromPoint(point, MONITOR_DEFAULTTONEAREST), &monitor)) return;
    RECT work = monitor.rcWork;
    int preferred_w = initial_width;
    int preferred_h = initial_height ? initial_height : work.bottom - work.top;
    if (custom_size && (width > height) != (preferred_w > preferred_h)) {
        preferred_w = initial_height;
        preferred_h = initial_width;
    }
    if (opening) {
        point.x = work.left + (work.right - work.left) / 2;
        point.y = work.top + (work.bottom - work.top) / 2;
    }
    int available_w = MIN(preferred_w, (work.right - work.left) * (custom_size || width < height ? 100 : 94) / 100);
    int available_h = MIN(preferred_h, (work.bottom - work.top) * (custom_size || width < height ? 100 : 94) / 100);
    double scale = MIN((double) available_w / width, (double) available_h / height);
    if (!custom_size && width >= height) scale = MIN(1.0, scale);
    int w = MAX(1, (int) (width * scale + 0.5));
    int h = MAX(1, (int) (height * scale + 0.5));
    int x = CLAMP(point.x - w / 2, work.left, MAX(work.left, work.right - w));
    int y = CLAMP(point.y - h / 2, work.top, MAX(work.top, work.bottom - h));
    RECT target = {x, y, x + w, y + h};
    if (opening && g_atomic_int_get(&composition_requested) && !reduce_motion) {
        apple_cast_composition_opacity(0.0f);
        if (composition_video) begin_fade(ANIM_OPEN);
    }
    show_rect(hwnd, target);
    if (opening) {
        SetWindowPos(hwnd, pinned ? HWND_TOPMOST : HWND_TOP, 0, 0, 0, 0,
            SWP_NOACTIVATE | SWP_NOMOVE | SWP_NOSIZE);
        SetForegroundWindow(hwnd);
    }
}

static void update_controls(HWND hwnd, POINT cursor, HWND under_cursor) {
    RECT rect;
    if (!GetWindowRect(hwnd, &rect)) return;
    gboolean over_control = FALSE;
    for (int i = 0; i < CONTROL_COUNT; i++) {
        if (under_cursor && under_cursor == controls[i]) over_control = TRUE;
    }
    ULONGLONG now = GetTickCount64();
    if (stop_after_close || !IsWindowVisible(hwnd) || IsIconic(hwnd) || phase != ANIM_NONE) {
        controls_position = controls_velocity = 0.0;
        controls_last_tick = 0;
        controls_reveal_until = 0;
        hide_controls();
        return;
    }

    gboolean over_video = PtInRect(&rect, cursor) &&
        (GetAncestor(under_cursor, GA_ROOT) == hwnd || over_control || under_cursor == drag_surface);
    const int width = rect.right - rect.left, height = rect.bottom - rect.top;
    const gboolean landscape = width > height;
    const int diameter = landscape ? CLAMP((int)lround(width * 0.0242), 24, MAX_CONTROL_SIZE) : CLOSE_SIZE;
    const int gap = landscape ? MAX(2, (int)lround(width * 0.042) - diameter) : 8;
    const int top_inset = landscape ? MAX(2, (int)lround(height * 0.058) - diameter / 2) :
        MAX(CLOSE_INSET, (int)ceil(apple_cast_corner_extent(width, height) * 0.225) + 2);
    const int side_inset = landscape ? MAX(2, (int)lround(width * 0.09) - diameter / 2) : MAX(22, top_inset);
    const gboolean narrow = width < 4 * diameter + 2 * side_inset + 3 * gap;
    const int rows = narrow ? 2 : 1;
    const int controls_bottom = rect.top + top_inset + rows * diameter + (rows - 1) * gap;
    gboolean show = drag_action && drag_started ? drag_show_controls :
        over_video && (cursor.y < controls_bottom || now < controls_reveal_until);
    double target = show ? 1.0 : 0.0;
    double elapsed = controls_last_tick ? MIN(0.032, (now - controls_last_tick) / 1000.0) : 0.016;
    controls_last_tick = now;
    if (reduce_motion) {
        controls_position = target;
        controls_velocity = 0.0;
    } else {
        /* ios-page.js uses these same spring response and damping pairs. */
        double omega = 2.0 * G_PI / (show ? 0.48 : 0.36);
        double damping = show ? 0.86 : 0.90;
        while (elapsed > 0.0) {
            double step = MIN(elapsed, 0.008);
            controls_velocity += (omega * omega * (target - controls_position) -
                2.0 * damping * omega * controls_velocity) * step;
            controls_position += controls_velocity * step;
            elapsed -= step;
        }
        if (fabs(controls_position - target) < 0.002 && fabs(controls_velocity) < 0.03) {
            controls_position = target;
            controls_velocity = 0.0;
        }
    }

    BYTE opacity = (BYTE) lround(CLAMP(controls_position, 0.0, 1.0) * 255.0);
    if (!opacity) {
        hide_controls();
        return;
    }
    static int paint_state[CONTROL_COUNT];
    for (int i = 0; i < CONTROL_COUNT; i++) {
        HWND control = controls[i];
        const gboolean left = i == CONTROL_PIN || i == CONTROL_FULLSCREEN;
        const gboolean inner = i == CONTROL_FULLSCREEN || i == CONTROL_MINIMIZE;
        const int pitch = diameter + gap;
        const int offset = side_inset + (!narrow && inner ? pitch : 0);
        const int x = left ? rect.left + offset : rect.right - offset - diameter;
        const int y = rect.top + top_inset + (narrow && inner ? pitch : 0);
        int hovered = under_cursor == control;
        int state = (diameter << 10) | opacity | (hovered << 8) | ((i == CONTROL_PIN && pinned) << 9);
        if (state != paint_state[i] && paint_control(control, hovered, i, opacity, diameter)) paint_state[i] = state;
        RECT current;
        if (!IsWindowVisible(control) || !GetWindowRect(control, &current) ||
            current.left != x || current.top != y)
            SetWindowPos(control, HWND_TOP, x, y, diameter, diameter,
                SWP_NOACTIVATE | SWP_NOOWNERZORDER | SWP_SHOWWINDOW);
    }
}

static LRESULT CALLBACK video_proc(HWND hwnd, UINT message, WPARAM wparam, LPARAM lparam) {
    switch (message) {
    case WM_MOUSEMOVE:
    case WM_MOUSELEAVE:
        if (capsule && hwnd == host) apple_capsule_pointer(hwnd, message == WM_MOUSELEAVE);
        break;
    case WM_KEYDOWN:
        if (hwnd == host && wparam == VK_ESCAPE && fullscreen && !stop_after_close) {
            toggle_fullscreen(hwnd);
            return 0;
        }
        break;
    case WM_LBUTTONUP:
        if (hwnd == host && fullscreen && !stop_after_close)
            reveal_controls();
        return 0;
    case APP_VIDEO_TOGGLE_TOPMOST: {
        if (hwnd != host || stop_after_close || IsIconic(hwnd)) return 0;
        BOOL enabled = !(GetWindowLongPtrW(hwnd, GWL_EXSTYLE) & WS_EX_TOPMOST);
        if (SetWindowPos(hwnd, enabled ? HWND_TOPMOST : HWND_NOTOPMOST,
                         0, 0, 0, 0, SWP_NOACTIVATE | SWP_NOMOVE | SWP_NOSIZE)) {
            pinned = (GetWindowLongPtrW(hwnd, GWL_EXSTYLE) & WS_EX_TOPMOST) != 0;
            if (fullscreen) layout_fullscreen(hwnd);
            if (capsule) sync_capsule();
            else SetWindowTextW(controls[CONTROL_PIN], pinned ? L"Disable always on top" : L"Enable always on top");
        }
        return 0;
    }
    case WM_SYSCOMMAND:
        if (hwnd == host && stop_after_close && (wparam & 0xfff0) == SC_MINIMIZE) return 0;
        break;
    case WM_SIZE:
        if (hwnd == host && wparam != SIZE_MINIMIZED &&
            iphone_corners != use_iphone_corners(hwnd))
            PostMessageW(hwnd, APP_VIDEO_CORNERS, corner_mode, 0);
        if (hwnd == host && wparam == SIZE_MINIMIZED) {
            was_minimized = TRUE;
            if (phase == ANIM_OPEN) {
                phase = ANIM_NONE;
                apple_cast_composition_opacity(1.0f);
            }
            if (GetCapture() == drag_surface) ReleaseCapture();
            ShowWindow(drag_surface, SW_HIDE);
            ShowWindow(fullscreen_background, SW_HIDE);
            hide_controls();
            if (capsule && phase == ANIM_NONE) KillTimer(hwnd, 1);
        } else if (hwnd == host && was_minimized && wparam == SIZE_RESTORED) {
            was_minimized = FALSE;
            if (!stop_after_close && (layout_pending || fullscreen)) {
                layout_pending = FALSE;
                layout_video(hwnd, last_width, last_height);
            } else if (!stop_after_close) {
                RECT client;
                if (GetClientRect(hwnd, &client)) {
                    publish_viewport(client.right, client.bottom);
                    if (composition_video)
                        apple_cast_composition_resize(client.right, client.bottom);
                }
                RECT bounds;
                if (GetWindowRect(hwnd, &bounds))
                    update_drag_surface(bounds.left, bounds.top, bounds.right - bounds.left, bounds.bottom - bounds.top);
                sync_capsule();
            }
        }
        break;
    case APP_VIDEO_FULLSCREEN:
        toggle_fullscreen(hwnd);
        return 0;
    case APP_VIDEO_CORNERS: {
        if (hwnd != host) return 0;
        corner_mode = wparam <= CORNERS_AUTO ? (int) wparam : CORNERS_DEFAULT;
        update_corner_mode(hwnd);
        RECT bounds;
        if (!IsIconic(hwnd) && GetWindowRect(hwnd, &bounds)) {
            const int w = bounds.right - bounds.left, h = bounds.bottom - bounds.top;
            if (composition_video) apple_cast_composition_resize(w, h);
            else if (!fullscreen || corner_mode == CORNERS_AUTO) apply_corner_region(hwnd, w, h);
            update_drag_surface(bounds.left, bounds.top, w, h);
            sync_capsule();
        }
        return 0;
    }
    case APP_VIDEO_REFRESH: {
        RECT rect;
        if (composition_video && !IsIconic(hwnd) && GetClientRect(hwnd, &rect))
            apple_cast_composition_resize(rect.right, rect.bottom);
        return 0;
    }
    case APP_VIDEO_COMPOSITION:
        if (apple_cast_composition_attach(hwnd, (void *) lparam)) {
            if (!composition_video) {
                SetWindowRgn(hwnd, NULL, TRUE);
                if (!reduce_motion && !stop_after_close && !IsIconic(hwnd)) begin_fade(ANIM_OPEN);
            }
            composition_video = TRUE;
            g_print("Apple Cast: antialiased video composition active\n");
        } else {
            g_print("Apple Cast: could not attach video composition\n");
        }
        return 0;
    case APP_VIDEO_SIZE:
        if (!stop_after_close && (phase == ANIM_CLOSE || (int) wparam != last_width || (int) lparam != last_height)) {
            last_width = (int) wparam;
            last_height = (int) lparam;
            g_print("Apple Cast video: %d x %d pixels\n", last_width, last_height);
            if (was_minimized) layout_pending = TRUE;
            else layout_video(hwnd, last_width, last_height);
        }
        return 0;
    case APP_VIDEO_PAUSE:
        if (!paused && !stop_after_close && IsWindowVisible(hwnd)) {
            paused = TRUE;
            g_print("Apple Cast video paused: waiting for frames\n");
        }
        return 0;
    case APP_VIDEO_RESUME:
        if (paused && !stop_after_close) {
            paused = FALSE;
            g_print("Apple Cast video resumed: receiving frames\n");
        }
        return 0;
    case WM_TIMER: {
        if (phase != ANIM_NONE) {
            animation_frame(hwnd);
        } else if (!capsule) {
            POINT cursor;
            if (GetCursorPos(&cursor)) update_controls(hwnd, cursor, WindowFromPoint(cursor));
        }
        return 0;
    }
    case WM_CLOSE:
        if (!stop_after_close) {
            stop_after_close = TRUE;
            if (capsule) KillTimer(hwnd, 1);
            phase = ANIM_NONE;
            hide_controls();
            ShowWindow(drag_surface, SW_HIDE);
            g_print("Apple Cast: stopping reception\n");
            g_atomic_int_set(&service_stop_requested, 1);
        }
        return 0;
    case APP_VIDEO_STREAM_ENDED:
        if (!stop_after_close) begin_hide(hwnd);
        return 0;
    case APP_VIDEO_SERVICE_STOPPED:
        stop_after_close = TRUE;
        begin_hide(hwnd);
        return 0;
    }
    return DefWindowProcW(hwnd, message, wparam, lparam);
}

static gpointer window_thread(gpointer ready) {
    reduce_motion = g_strcmp0(g_getenv("APPLE_CAST_REDUCE_MOTION"), "1") == 0;
    const char *corners = g_getenv("APPLE_CAST_WINDOW_CORNERS");
    corner_mode = g_strcmp0(corners, "auto") == 0 ? CORNERS_AUTO :
        g_strcmp0(corners, "iphone") == 0 ? CORNERS_IPHONE : CORNERS_DEFAULT;
    update_corner_mode(NULL);
    const gchar *configured_height = g_getenv("APPLE_CAST_PORTRAIT_HEIGHT");
    if (configured_height) {
        gchar *end = NULL;
        gint64 height = g_ascii_strtoll(configured_height, &end, 10);
        if (end && !*end && height >= 200 && height <= 16384)
            initial_height = (int) height;
    }
    HINSTANCE instance = GetModuleHandleW(NULL);
    WNDCLASSW video_class = {
        .lpfnWndProc = video_proc, .hInstance = instance, .lpszClassName = L"AppleCastVideo",
        .hCursor = LoadCursorW(NULL, MAKEINTRESOURCEW(32512)), .hbrBackground = GetStockObject(BLACK_BRUSH)
    };
    WNDCLASSW control_class = {
        .lpfnWndProc = control_proc, .hInstance = instance, .lpszClassName = L"AppleCastClose",
        .hCursor = LoadCursorW(NULL, MAKEINTRESOURCEW(32649))
    };
    WNDCLASSW drag_class = {
        .lpfnWndProc = drag_proc, .hInstance = instance, .lpszClassName = L"AppleCastDrag",
        .hbrBackground = GetStockObject(BLACK_BRUSH)
    };
    RegisterClassW(&drag_class);
    RegisterClassW(&video_class);
    RegisterClassW(&control_class);
    DWORD window_style = WS_EX_APPWINDOW;
    if (g_atomic_int_get(&composition_requested)) window_style |= WS_EX_NOREDIRECTIONBITMAP;
    HWND created = CreateWindowExW(window_style, video_class.lpszClassName,
        L"Apple Cast", WS_POPUP | WS_SYSMENU | WS_MINIMIZEBOX | WS_CLIPCHILDREN, 0, 0, 320, 680, NULL, NULL, instance, NULL);
    g_atomic_pointer_set(&host, created);
    if (created) {
        drag_surface = CreateWindowExW(WS_EX_TOOLWINDOW | WS_EX_LAYERED, drag_class.lpszClassName,
            L"Move or resize", WS_POPUP, 0, 0, 1, 1, host, NULL, instance, NULL);
        if (drag_surface) SetLayeredWindowAttributes(drag_surface, 0, 1, LWA_ALPHA);
        fullscreen_background = CreateWindowExW(WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE, video_class.lpszClassName,
            L"", WS_POPUP, 0, 0, 1, 1, NULL, NULL, instance, NULL);
        capsule = apple_capsule_create(host, APP_VIDEO_FULLSCREEN, APP_VIDEO_TOGGLE_TOPMOST);
        const wchar_t *labels[CONTROL_COUNT] = { L"Close mirroring", L"Minimize", L"Fullscreen", L"Enable always on top" };
        for (int i = 0; !capsule && i < CONTROL_COUNT; i++) {
            controls[i] = CreateWindowExW(WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE | WS_EX_LAYERED,
                control_class.lpszClassName, labels[i], WS_POPUP, 0, 0, CLOSE_SIZE, CLOSE_SIZE,
                host, NULL, instance, NULL);
        }

    }
    if (host) {
        if (!capsule) SetTimer(host, 1, 16, NULL);
        g_print("Apple Cast window handle: %" G_GUINTPTR_FORMAT "\n", (guintptr) host);
    }
    SetEvent((HANDLE) ready);
    if (!host) return NULL;
    MSG msg;
    while (GetMessageW(&msg, NULL, 0, 0) > 0) {
        TranslateMessage(&msg);
        DispatchMessageW(&msg);
    }
    if (capsule) apple_capsule_destroy();
    return NULL;
}

guintptr apple_cast_window_handle(void) {
    if (g_once_init_enter(&initialized)) {
        HANDLE ready = CreateEventW(NULL, TRUE, FALSE, NULL);
        if (ready) {
            GThread *thread = g_thread_new("apple-cast-window", window_thread, ready);
            WaitForSingleObject(ready, INFINITE);
            CloseHandle(ready);
            g_thread_unref(thread);
        }
        g_once_init_leave(&initialized, (gsize) 1);
    }
    return (guintptr) host;
}

GstPadProbeReturn apple_cast_video_caps(GstPad *pad, GstPadProbeInfo *probe, gpointer unused) {
    const gchar *size_key = "apple-cast-pending-video-size";
    if (GST_PAD_PROBE_INFO_TYPE(probe) & GST_PAD_PROBE_TYPE_BUFFER) {
        guint source_size = GPOINTER_TO_UINT(g_object_steal_data(G_OBJECT(pad), size_key));
        if (source_size) {
            const gchar *previous_key = "apple-cast-video-size";
            guint previous_size = GPOINTER_TO_UINT(g_object_get_data(G_OBJECT(pad), previous_key));
            g_object_set_data(G_OBJECT(pad), previous_key, GUINT_TO_POINTER(source_size));
            if (previous_size && previous_size != source_size) {
                /* A resolution change can run past the sink's lateness deadline.
                 * Present its first frame immediately, even when it is the only frame. */
                GstBuffer *frame = gst_buffer_make_writable(GST_PAD_PROBE_INFO_BUFFER(probe));
                GST_BUFFER_PTS(frame) = GST_CLOCK_TIME_NONE;
                GST_BUFFER_DTS(frame) = GST_CLOCK_TIME_NONE;
                GST_PAD_PROBE_INFO_DATA(probe) = frame;
                g_print("Apple Cast video: presenting resolution change without clock wait\n");
            }
            HWND window = (HWND) apple_cast_window_handle();
            if (window) PostMessageW(window, APP_VIDEO_SIZE, source_size >> 16, source_size & 0xffff);
        }
        if (g_atomic_int_compare_and_exchange(&pending_resume, 1, 0)) {
            HWND window = (HWND) apple_cast_window_handle();
            if (window) PostMessageW(window, APP_VIDEO_RESUME, 0, 0);
        }
        if (!unused) return GST_PAD_PROBE_OK;
        GstElement *sink = gst_pad_get_parent_element(pad);
        if (!sink) return GST_PAD_PROBE_OK;
        gpointer chain = NULL;
        g_object_get(sink, "swapchain", &chain, NULL);
        if (chain) {
            HWND window = (HWND) apple_cast_window_handle();
            const gchar *chain_key = "apple-cast-chain";
            if (chain != g_object_get_data(G_OBJECT(pad), chain_key)) {
                apple_cast_swapchain_retain(chain);
                if (window && PostMessageW(window, APP_VIDEO_COMPOSITION, 0, (LPARAM) chain)) {
                    g_object_set_data(G_OBJECT(pad), chain_key, chain);
                    g_object_set_data(G_OBJECT(pad), "apple-cast-viewport", NULL);
                } else {
                    apple_cast_swapchain_release(chain);
                }
            }
            guint requested = (guint) g_atomic_int_get(&viewport);
            /* Present the first frame of new caps before requesting a viewport resize.
             * A still photo may send only one frame at its new resolution. */
            if (!source_size && requested &&
                requested != GPOINTER_TO_UINT(g_object_get_data(G_OBJECT(pad), "apple-cast-viewport"))) {
                if (!apple_cast_swapchain_matches(chain, requested >> 16, requested & 0xffff))
                    g_signal_emit_by_name(sink, "resize", requested >> 16, requested & 0xffff);
                g_object_set_data(G_OBJECT(pad), "apple-cast-viewport", GUINT_TO_POINTER(requested));
                g_object_set_data(G_OBJECT(pad), "apple-cast-refresh", GUINT_TO_POINTER(requested));
            }
            guint refresh = GPOINTER_TO_UINT(g_object_get_data(G_OBJECT(pad), "apple-cast-refresh"));
            if (refresh && apple_cast_swapchain_matches(chain, refresh >> 16, refresh & 0xffff)) {
                g_object_set_data(G_OBJECT(pad), "apple-cast-refresh", NULL);
                if (window) PostMessageW(window, APP_VIDEO_REFRESH, 0, 0);
            }
        }
        gst_object_unref(sink);
        return GST_PAD_PROBE_OK;
    }
    GstEvent *event = GST_PAD_PROBE_INFO_EVENT(probe);
    if (GST_EVENT_TYPE(event) == GST_EVENT_CAPS) {
        GstCaps *caps;
        GstVideoInfo info;
        gst_event_parse_caps(event, &caps);
        if (gst_video_info_from_caps(&info, caps) &&
            info.width > 0 && info.width <= 16384 && info.height > 0 && info.height <= 16384) {
            if (unused) {
                g_atomic_int_set(&composition_requested, 1);
                // Reused sink pads can retain the previous session's resize state.
                g_object_set_data(G_OBJECT(pad), "apple-cast-viewport", NULL);
                g_object_set_data(G_OBJECT(pad), "apple-cast-refresh", NULL);
            }
            guint source_size = ((guint) info.width << 16) | (guint) info.height;
            g_object_set_data(G_OBJECT(pad), size_key, GUINT_TO_POINTER(source_size));
        }

    }
    return GST_PAD_PROBE_OK;
}

void apple_cast_window_pause(void) {
    HWND window = g_atomic_pointer_get(&host);
    if (window) {
        PostMessageW(window, APP_VIDEO_PAUSE, 0, 0);
        g_atomic_int_set(&pending_resume, 1);
    }
}

void apple_cast_window_hide_stream(void) {
    HWND window = g_atomic_pointer_get(&host);
    if (window) PostMessageW(window, APP_VIDEO_STREAM_ENDED, 0, 0);
}

bool apple_cast_window_stop_requested(void) {
    return g_atomic_int_get(&service_stop_requested) != 0;
}

void apple_cast_window_service_stopped(void) {
    HWND window = g_atomic_pointer_get(&host);
    if (!window) return;
    g_atomic_int_set(&close_animation_done, 0);
    if (!PostMessageW(window, APP_VIDEO_SERVICE_STOPPED, 0, 0)) return;
    gint64 deadline = g_get_monotonic_time() + 2 * G_USEC_PER_SEC;
    while (!g_atomic_int_get(&close_animation_done) && g_get_monotonic_time() < deadline)
        g_usleep(10000);
}