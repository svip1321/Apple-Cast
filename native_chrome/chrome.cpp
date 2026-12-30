// Apple Cast WinForms/WebView2 adapter. The animation and input engine lives in
// OpenOS's traffic_lights.hpp. All HWND and DComp work stays on the UI thread.
#include "traffic_lights.hpp"
#include <dwmapi.h>

namespace {
constexpr UINT_PTR Id = 0x43415354;
constexpr int Win11RadiusDip = 20;
constexpr wchar_t StripClass[] = L"AppleCast.FrameInput.1";
int hit(HWND form, POINT pt) {
    RECT rc{};
    GetClientRect(form, &rc);
    int dpi = GetDpiForWindow(form);
    if (!IsZoomed(form)) {
        int edge = MulDiv(6, dpi, 96);
        bool l = pt.x < edge, r = pt.x >= rc.right - edge;
        bool t = pt.y < edge, b = pt.y >= rc.bottom - edge;
        if (t) return l ? HTTOPLEFT : r ? HTTOPRIGHT : HTTOP;
        if (b) return l ? HTBOTTOMLEFT : r ? HTBOTTOMRIGHT : HTBOTTOM;
        if (l) return HTLEFT;
        if (r) return HTRIGHT;
    }
    return pt.y < MulDiv(40, dpi, 96) && pt.x < rc.right - MulDiv(112, dpi, 96)
        ? HTCAPTION : HTCLIENT;
}

// A WebView2 child receives mouse input instead of its WinForms parent. Route
// just the title and resize strips to Windows' own move/size modal loop.
LRESULT CALLBACK stripProc(HWND h, UINT msg, WPARAM w, LPARAM l) {
    HWND form = GetParent(h);
    if (msg == WM_ERASEBKGND) return 1;
    if (msg == WM_NCHITTEST) return HTCLIENT;
    if (msg == WM_SETCURSOR || msg == WM_LBUTTONDOWN || msg == WM_LBUTTONDBLCLK ||
        msg == WM_RBUTTONUP) {
        POINT screen{};
        if (msg == WM_SETCURSOR) GetCursorPos(&screen);
        else {
            screen = {GET_X_LPARAM(l), GET_Y_LPARAM(l)};
            ClientToScreen(h, &screen);
        }
        POINT pt = screen;
        ScreenToClient(form, &pt);
        int part = hit(form, pt);
        if (msg == WM_SETCURSOR) {
            LPWSTR cursor = IDC_ARROW;
            if (part == HTLEFT || part == HTRIGHT) cursor = IDC_SIZEWE;
            if (part == HTTOP || part == HTBOTTOM) cursor = IDC_SIZENS;
            if (part == HTTOPLEFT || part == HTBOTTOMRIGHT) cursor = IDC_SIZENWSE;
            if (part == HTTOPRIGHT || part == HTBOTTOMLEFT) cursor = IDC_SIZENESW;
            SetCursor(LoadCursorW(nullptr, cursor));
            return TRUE;
        }
        if (part == HTCLIENT) return 0;
        if (msg == WM_LBUTTONDBLCLK && part == HTCAPTION) {
            ShowWindow(form, IsZoomed(form) ? SW_RESTORE : SW_MAXIMIZE);
            return 0;
        }
        return SendMessageW(form, msg == WM_RBUTTONUP ? WM_NCRBUTTONUP : WM_NCLBUTTONDOWN,
                            part, MAKELPARAM(screen.x, screen.y));
    }
    return DefWindowProcW(h, msg, w, l);
}

// Windows 11 uses an antialiased composition edge instead of DWM's fixed
// radius. The Windows 10 rendering path keeps its original settings.
struct Backdrop {
    template<class T> using Ptr = Microsoft::WRL::ComPtr<T>;
    std::shared_ptr<openos_overlay::Device> dev = openos_overlay::Device::acquire();
    Ptr<IDCompositionTarget> target;
    Ptr<IDCompositionVisual> root, fill;
    Ptr<IDCompositionRectangleClip> clip;
    Ptr<IDCompositionSurface> pixel;
    bool dark = false;
    const bool custom;
    explicit Backdrop(HWND h, bool useCustom = false) : custom(useCustom) {
        using openos_overlay::check;
        auto* d = dev->comp.Get();
        check(d->CreateTargetForHwnd(h, FALSE, &target));
        check(d->CreateVisual(&root));
        check(d->CreateVisual(&fill));
        check(d->CreateRectangleClip(&clip));
        if (custom) {
            check(root->SetBorderMode(DCOMPOSITION_BORDER_MODE_SOFT));
            check(clip->SetLeft(0.f));
            check(clip->SetTop(0.f));
        }
        check(root->SetClip(clip.Get()));
        check(root->AddVisual(fill.Get(), TRUE, nullptr));
        check(target->SetRoot(root.Get()));
        check(d->CreateSurface(1,1,DXGI_FORMAT_B8G8R8A8_UNORM,DXGI_ALPHA_MODE_PREMULTIPLIED,&pixel));
        check(fill->SetContent(pixel.Get()));
        check(fill->SetBitmapInterpolationMode(DCOMPOSITION_BITMAP_INTERPOLATION_MODE_NEAREST_NEIGHBOR));
        theme(false);
    }
    void theme(bool black) {
        Ptr<IDXGISurface> dx;
        POINT offset{};
        if (FAILED(pixel->BeginDraw(nullptr, IID_PPV_ARGS(&dx), &offset))) return;
        Ptr<ID3D11Texture2D> tex;
        if (SUCCEEDED(dx.As(&tex))) {
            Ptr<ID3D11DeviceContext> context;
            dev->gpu->GetImmediateContext(&context);
            D3D11_BOX box{UINT(offset.x),UINT(offset.y),0,UINT(offset.x+1),UINT(offset.y+1),1};
            const UINT color = black ? 0xff000000 : 0xfff2f5f0;
            context->UpdateSubresource(tex.Get(),0,&box,&color,4,4);
            dark = black;
        }
        tex.Reset();dx.Reset();pixel->EndDraw();dev->comp->Commit();
    }
    void resize(HWND web, int width, int height, int radius) {
        fill->SetTransform(D2D1::Matrix3x2F::Scale(float(width),float(height)));
        clip->SetRight(float(width));clip->SetBottom(float(height));
        float r = float(radius);
        clip->SetTopLeftRadiusX(r);clip->SetTopLeftRadiusY(r);
        clip->SetTopRightRadiusX(r);clip->SetTopRightRadiusY(r);
        clip->SetBottomLeftRadiusX(r);clip->SetBottomLeftRadiusY(r);
        clip->SetBottomRightRadiusX(r);clip->SetBottomRightRadiusY(r);
        dev->comp->Commit();
        HRGN area = radius ? CreateRoundRectRgn(0,0,width+1,height+1,2*radius+6,2*radius+6) : CreateRectRgn(0,0,width,height);
        if (!SetWindowRgn(web,area,TRUE) && area) DeleteObject(area);
    }
};

struct Frame {
    HWND form, web;
    HWND strips[4]{};
    openos::TrafficLights controls;
    std::unique_ptr<Backdrop> backdrop;
    bool sizing = false;
    int lastWidth = 0, lastHeight = 0, lastDpi = 0;
    bool lastZoom = false;
    explicit Frame(HWND f, HWND v) : form(f), web(v) {}
    ~Frame() {
        for (HWND strip : strips) if (IsWindow(strip)) DestroyWindow(strip);
    }
    bool createStrips() {
        WNDCLASSW wc{};
        wc.hInstance = GetModuleHandleW(nullptr);
        wc.style = CS_DBLCLKS;
        wc.lpfnWndProc = stripProc;
        wc.hbrBackground = static_cast<HBRUSH>(GetStockObject(BLACK_BRUSH));
        wc.lpszClassName = StripClass;
        if (!RegisterClassW(&wc) && GetLastError() != ERROR_CLASS_ALREADY_EXISTS) return false;
        for (auto& strip : strips) {
            strip = CreateWindowExW(WS_EX_NOACTIVATE | WS_EX_LAYERED, StripClass, L"",
                                    WS_CHILD, 0, 0, 1, 1, form, nullptr, wc.hInstance, nullptr);
            if (!strip || !SetLayeredWindowAttributes(strip, 0, 1, LWA_ALPHA)) return false;
        }
        return true;
    }
    RECT location() const {
        RECT r{};
        GetClientRect(form, &r);
        int dpi = GetDpiForWindow(form);
        int pad = MulDiv(5, dpi, 96);
        return {r.right - MulDiv(100, dpi, 96) - pad, pad,
                r.right - pad, MulDiv(38, dpi, 96) + pad};
    }
    bool start() {
        if (!createStrips()) return false;
        return controls.show(form, location(), [h=form](openos::TrafficAction action) {
            // Let DWM run the user's system animations after releasing capture.
            WPARAM command = action == openos::TrafficAction::Close ? SC_CLOSE :
                              action == openos::TrafficAction::Minimize ? SC_MINIMIZE :
                              IsZoomed(h) ? SC_RESTORE : SC_MAXIMIZE;
            PostMessageW(h, WM_SYSCOMMAND, command, 0);
        }, IsZoomed(form) != FALSE, true, true);
    }
    void layout(bool force = false) {
        if (sizing || IsIconic(form)) return;
        RECT rc{};
        GetClientRect(form, &rc);
        int width = rc.right, height = rc.bottom, dpi = GetDpiForWindow(form);
        bool zoom = IsZoomed(form) != FALSE;
        if (width < 1 || height < 1) return;
        if (!force && width == lastWidth && height == lastHeight && lastDpi == dpi && lastZoom == zoom) return;
        sizing = true;
        lastWidth = width; lastHeight = height; lastDpi = dpi; lastZoom = zoom;
        int edge = zoom ? 0 : MulDiv(6, dpi, 96), title = MulDiv(40, dpi, 96);
        auto place = [&](int n, int x, int y, int w, int h) {
            SetWindowPos(strips[n], HWND_TOP, x, y, w, h,
                SWP_NOACTIVATE | SWP_NOOWNERZORDER | (w && h ? SWP_SHOWWINDOW : SWP_HIDEWINDOW));
        };
        place(0, 0, 0, width, title);
        place(1, 0, title, edge, height-title);
        place(2, width-edge, title, edge, height-title);
        place(3, edge, height-edge, width-2*edge, edge);
        if (backdrop) {
            int radius = backdrop->custom ? std::min({MulDiv(Win11RadiusDip,dpi,96),width/2,height/2})
                                          : MulDiv(9,dpi,96);
            backdrop->resize(web,width,height,zoom ? 0 : radius);
        }
        controls.move(location());
        controls.setMaximized(zoom);
        POINT pt{};
        if (!GetCursorPos(&pt) || !ScreenToClient(form, &pt) || !PtInRect(&rc, pt) ||
            pt.x < width - MulDiv(105, dpi, 96) || pt.y > MulDiv(43, dpi, 96)) controls.leave();
        sizing = false;
    }
};

LRESULT CALLBACK frameProc(HWND h, UINT msg, WPARAM w, LPARAM l, UINT_PTR id, DWORD_PTR data) {
    auto& frame = *reinterpret_cast<Frame*>(data);
    switch (msg) {
    case WM_GETMINMAXINFO: {
        auto result = DefSubclassProc(h, msg, w, l);
        auto& bounds = *reinterpret_cast<MINMAXINFO*>(l);
        MONITORINFO mi{};
        mi.cbSize = sizeof(mi);
        if (GetMonitorInfoW(MonitorFromWindow(h,MONITOR_DEFAULTTONEAREST), &mi)) {
            // The regular invisible sizing borders would extend a custom frame
            // beyond the work area and shift the client origin on maximize.
            bounds.ptMaxPosition = {mi.rcWork.left-mi.rcMonitor.left, mi.rcWork.top-mi.rcMonitor.top};
            bounds.ptMaxSize = {mi.rcWork.right-mi.rcWork.left, mi.rcWork.bottom-mi.rcWork.top};
        }
        return result;
    }
    case WM_NCCALCSIZE:
        if (w && (IsZoomed(h) || (GetWindowLongPtrW(h,GWL_STYLE) & WS_MAXIMIZE))) {
            auto& r = reinterpret_cast<NCCALCSIZE_PARAMS*>(l)->rgrc[0];
            MONITORINFO info{};
            info.cbSize = sizeof(info);
            if (GetMonitorInfoW(MonitorFromRect(&r, MONITOR_DEFAULTTONEAREST), &info)) r = info.rcWork;
        }
        return 0;
    case WM_NCPAINT: return 0;
    case WM_NCACTIVATE: return DefWindowProcW(h, msg, w, -1);
    case WM_ERASEBKGND:
        if (frame.backdrop && frame.backdrop->custom) return 1;
        break;
    case WM_PAINT:
        if (frame.backdrop && frame.backdrop->custom) {
            // WinForms has already created a redirected HWND. Clear its
            // glass backing to transparent black, including the four corners.
            PAINTSTRUCT ps{};
            HDC dc = BeginPaint(h, &ps);
            FillRect(dc, &ps.rcPaint, static_cast<HBRUSH>(GetStockObject(BLACK_BRUSH)));
            EndPaint(h, &ps);
            return 0;
        }
        break;
    case WM_NCHITTEST: {
        POINT pt{GET_X_LPARAM(l), GET_Y_LPARAM(l)};
        ScreenToClient(h, &pt);
        return hit(h, pt);
    }
    case WM_SIZE:
    case WM_SHOWWINDOW:
    case WM_DPICHANGED: {
        if ((msg == WM_SIZE && w == SIZE_MINIMIZED) || (msg == WM_SHOWWINDOW && !w))
            frame.controls.leave();
        auto result = DefSubclassProc(h, msg, w, l);
        if (IsWindow(h)) frame.layout(msg != WM_SIZE);
        return result;
    }
    case WM_ACTIVATE:
        if (LOWORD(w) == WA_INACTIVE) frame.controls.leave();
        break;
    case WM_NCDESTROY:
        RemoveWindowSubclass(h, frameProc, id);
        delete &frame;
        break;
    }
    return DefSubclassProc(h, msg, w, l);
}
}

static BOOL attachFrame(HWND h, HWND web, bool win11) noexcept {
    if (GetWindowThreadProcessId(h, nullptr) != GetCurrentThreadId() || !IsChild(h, web)) return FALSE;
    DWORD_PTR old{};
    if (GetWindowSubclass(h, frameProc, Id, &old)) return TRUE;
    try {
        auto frame = std::make_unique<Frame>(h, web);
        if (!frame->start()) return FALSE;
        if (!SetWindowSubclass(h, frameProc, Id, reinterpret_cast<DWORD_PTR>(frame.get()))) return FALSE;
        auto* installed = frame.release();
        DWORD corners = 2, border = 0xfffffffe;
        if (!win11) {
            if (FAILED(DwmSetWindowAttribute(h, 33, &corners, sizeof(corners)))) {
                try {
                    installed->backdrop = std::make_unique<Backdrop>(h);
                    SetWindowLongPtrW(h, GWL_EXSTYLE, GetWindowLongPtrW(h, GWL_EXSTYLE) | WS_EX_NOREDIRECTIONBITMAP);
                } catch (...) {} // Preserve the existing Windows 10 fallback.
            }
        } else {
            try {
                auto backdrop = std::make_unique<Backdrop>(h, true);
                // A pre-existing WinForms HWND cannot opt into NOREDIRECTIONBITMAP.
                // Isolate the opaque WebView before enabling transparent margins.
                const MARGINS glass{-1,-1,-1,-1};
                const auto webStyle = GetWindowLongPtrW(web, GWL_EXSTYLE);
                SetWindowLongPtrW(web, GWL_EXSTYLE, webStyle | WS_EX_LAYERED);
                if (SetLayeredWindowAttributes(web, 0, 255, LWA_ALPHA) &&
                        SUCCEEDED(DwmExtendFrameIntoClientArea(h, &glass))) {
                    installed->backdrop = std::move(backdrop);
                    corners = 1; // Do not double-clip the custom radius.
                } else {
                    SetWindowLongPtrW(web, GWL_EXSTYLE, webStyle);
                }
            } catch (...) {} // Use DWM's native rounding if setup failed.
            DwmSetWindowAttribute(h, 33, &corners, sizeof(corners));
        }
        DwmSetWindowAttribute(h, 34, &border, sizeof(border));
        // WS_CAPTION and WS_THICKFRAME are DWM's animation eligibility flags.
        // WM_NCCALCSIZE removes the entire non-client area, including all
        // caption buttons. Never switch frame styles while minimizing.
        SetWindowLongPtrW(h, GWL_STYLE, (GetWindowLongPtrW(h, GWL_STYLE) & ~WS_POPUP) |
                          WS_OVERLAPPEDWINDOW | (win11 && installed->backdrop ? WS_CLIPCHILDREN : 0));
        BOOL disabled = FALSE;
        DwmSetWindowAttribute(h, DWMWA_TRANSITIONS_FORCEDISABLED, &disabled, sizeof(disabled));
        SetWindowPos(h, nullptr, 0, 0, 0, 0, SWP_FRAMECHANGED | SWP_NOMOVE | SWP_NOSIZE |
                     SWP_NOZORDER | SWP_NOACTIVATE);
        installed->layout(true);
        return TRUE;
    } catch (...) { return FALSE; }
}

extern "C" __declspec(dllexport) BOOL WINAPI AttachAppleCastFrame(HWND h, HWND web) noexcept {
    return attachFrame(h, web, false);
}

extern "C" __declspec(dllexport) BOOL WINAPI AttachAppleCastFrame11(HWND h, HWND web) noexcept {
    return attachFrame(h, web, true);
}

extern "C" __declspec(dllexport) void WINAPI SetAppleCastTheme(HWND h, BOOL dark) noexcept {
    DWORD_PTR data{};
    if (!GetWindowSubclass(h, frameProc, Id, &data)) return;
    auto& bg = reinterpret_cast<Frame*>(data)->backdrop;
    if (bg && bg->dark != (dark != FALSE)) bg->theme(dark != FALSE);
}
