// Window controls use their own small, unredirected popup. Never attach a
// second composition target to the video HWND or touch the video swap chain.
#define NOMINMAX
#ifndef UNICODE
#define UNICODE
#endif
#include "traffic_lights.hpp"

namespace {
constexpr wchar_t Class[] = L"AppleCast.VideoCapsule.1";
constexpr UINT_PTR TapTimer = 0x4341;
struct Toolbar {
    HWND window = nullptr;
    openos::VideoLights lights;
    RECT bounds{};
    HWND tracking = nullptr;
    bool shown = false;
    bool tapped = false;
    ~Toolbar() {
        lights.destroy();
        if (window && IsWindow(window)) DestroyWindow(window);
    }
};
// The window thread owns both the HWND and its compositor resources.
thread_local std::unique_ptr<Toolbar> bar;

LRESULT CALLBACK proc(HWND hwnd, UINT msg, WPARAM wp, LPARAM lp) {
    switch (msg) {
    case WM_MOUSEACTIVATE: return MA_NOACTIVATE;
    // CaptionLights handles the actual buttons first. Do not take the drag
    // gesture or the resize corner outside the pill.
    case WM_NCHITTEST: return HTTRANSPARENT;
    case WM_ERASEBKGND: return 1;
    case WM_TIMER:
        if (wp == TapTimer && bar && hwnd == bar->window) {
            KillTimer(hwnd, TapTimer);
            bar->tapped = false;
            bar->lights.revealFromVideo(bar->tracking != nullptr);
            return 0;
        }
        break;
    }
    return DefWindowProcW(hwnd, msg, wp, lp);
}

RECT placement(RECT r, UINT dpi, bool iphone) {
    const int w = r.right-r.left, h = r.bottom-r.top;
    const bool landscape = w > h;
    const double d = dpi / 96.0;
    // Scale from the actual picture, including when letterboxed. Limit the
    // width on small phones, and keep the whole pill inside the curved edge.
    const double preferred = landscape ? w*.0242 / 16.6 : w*.056 / 16.6;
    const double limit = std::min(w * (landscape ? .43 : .45) / 120., h * .21 / 36.);
    const double scale = std::min(limit, std::clamp(preferred, d, (landscape ? 2.5 : 1.55)*d));
    const int width = std::max(1, int(std::lround(120*scale)));
    const int height = std::max(1, int(std::lround(36*scale)));
    const int radius = iphone ? int(std::ceil(std::min(w,h)*.181)) : std::min(26,std::min(w,h)/10);
    const int inset = std::max(int(std::ceil(radius*.31)),int(std::lround(scale*5)));
    const int right = r.right - std::max(inset, int(std::lround(w*(landscape?.063:.045))));
    // Leave space for the island/status indicators on a portrait phone.
    const int top = r.top + std::max(inset, int(std::lround(landscape ? h*.058-height/2. : w*.14)));
    return {right-width,top,right,top+height};
}
}

extern "C" BOOL apple_capsule_create(HWND host, UINT toggleFull, UINT togglePin) noexcept {
    try {
        WNDCLASSW wc{};
        wc.hInstance = GetModuleHandleW(nullptr);
        wc.lpfnWndProc = proc;
        wc.hCursor = LoadCursorW(nullptr, IDC_ARROW);
        wc.lpszClassName = Class;
        if (!RegisterClassW(&wc) && GetLastError()!=ERROR_CLASS_ALREADY_EXISTS) return FALSE;
        auto next = std::make_unique<Toolbar>();
        next->window = CreateWindowExW(WS_EX_NOREDIRECTIONBITMAP | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE,
            Class, L"Apple Cast video controls", WS_POPUP, 0, 0, 120, 36, host, nullptr, wc.hInstance, nullptr);
        if (!next->window) return FALSE;
        if (!next->lights.show(next->window, {0,0,120,36}, [=](openos::TrafficAction action){
            using A = openos::TrafficAction;
            switch(action) {
            case A::Pin: PostMessageW(host, togglePin, 0, 0); break;
            case A::Close: PostMessageW(host, WM_CLOSE, 0, 0); break;
            case A::Minimize: PostMessageW(host, WM_SYSCOMMAND, SC_MINIMIZE, 0); break;
            case A::MaximizeRestore: PostMessageW(host, toggleFull, 0, 0); break;
            }
        },false,true,false)) return FALSE;
        wchar_t reduced[2]{};
        next->lights.setReducedMotion(GetEnvironmentVariableW(L"APPLE_CAST_REDUCE_MOTION",reduced,2)==1 && reduced[0]==L'1');
        bar = std::move(next);
        return TRUE;
    } catch (...) { return FALSE; }
}

extern "C" void apple_capsule_layout(HWND host, BOOL fullscreen, BOOL pinned, BOOL iphone) {
    RECT r{};
    if (!bar || !GetWindowRect(host,&r) || r.right<=r.left || r.bottom<=r.top) return;
    auto& b = *bar;
    RECT rc = placement(r,GetDpiForWindow(host),iphone!=FALSE);
    int w = rc.right-rc.left, h = rc.bottom-rc.top;
    if (!b.shown || !EqualRect(&rc,&b.bounds)) {
        if (!b.shown || w!=b.bounds.right-b.bounds.left || h!=b.bounds.bottom-b.bounds.top)
            b.lights.move({0,0,w,h});
        b.bounds = rc;
    }
    b.lights.setPinned(pinned!=FALSE);
    b.lights.setMaximized(fullscreen!=FALSE);
    // Move above our own drag surface without taking focus or setting an
    // independent topmost flag. The popup inherits pinning from its owner.
    SetWindowPos(b.window, HWND_TOP, rc.left,rc.top,w,h,
        SWP_NOACTIVATE | SWP_NOOWNERZORDER | SWP_SHOWWINDOW);
    b.shown = true;
}

// Both popups belong to the video thread. Ask the actual controls so that
// a hidden capsule never makes a dead area in the draggable picture.
extern "C" BOOL apple_capsule_hit(LPARAM screenPoint) {
    if (!bar || !bar->shown) return FALSE;
    POINT point{GET_X_LPARAM(screenPoint), GET_Y_LPARAM(screenPoint)};
    return PtInRect(&bar->bounds, point) &&
           SendMessageW(bar->window, WM_NCHITTEST, 0, screenPoint) == HTCLIENT;
}

extern "C" void apple_capsule_hide(void) {
    if (!bar || !bar->shown) return;
    auto& b = *bar;
    KillTimer(b.window,TapTimer);
    b.tracking = nullptr;
    b.tapped = b.shown = false;
    b.lights.leave();
    ShowWindow(b.window,SW_HIDE);
}
extern "C" void apple_capsule_tap(void) {
    if (!bar || !bar->shown) return;
    bar->lights.revealFromVideo(true);
    bar->tapped = SetTimer(bar->window,TapTimer,2200,nullptr)!=0;
}
extern "C" void apple_capsule_pointer(HWND source, BOOL leaving) {
    if (!bar || !bar->shown) return;
    auto& b = *bar;
    POINT pt{};
    bool inBand = !leaving && GetCursorPos(&pt) && pt.x>=b.bounds.left &&
                pt.y<b.bounds.bottom && GetCapture()==nullptr;
    if (inBand && b.tracking!=source) {
        TRACKMOUSEEVENT event{sizeof(event),TME_LEAVE,source,0};
        if (TrackMouseEvent(&event)) b.tracking=source;
    } else if (!inBand && b.tracking==source) {
        b.tracking=nullptr;
    }
    if(!b.tapped) b.lights.revealFromVideo(b.tracking!=nullptr,
        inBand ? pt.x-b.bounds.left : -1, inBand ? pt.y-b.bounds.top : -1);
}
extern "C" void apple_capsule_destroy(void) { bar.reset(); }

