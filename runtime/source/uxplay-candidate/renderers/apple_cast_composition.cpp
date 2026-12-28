/* DirectComposition presentation for antialiased video corners on Windows 10 and 11. */
#define NOMINMAX
#include <windows.h>
#include <algorithm>
#include <dcomp.h>
#include <dxgi.h>
#include <d3d12.h>
#include <glib.h>
#include <wrl/client.h>

using Microsoft::WRL::ComPtr;

static ComPtr<IDCompositionDevice> device;
static ComPtr<IDCompositionTarget> target;
static ComPtr<IDCompositionVisual> root;
static ComPtr<IDCompositionVisual> video;
static ComPtr<IDCompositionRectangleClip> clip;
static ComPtr<IDCompositionScaleTransform> scale;
static ComPtr<IDCompositionEffectGroup> opacity_effect;
static bool iphone_corners;

extern "C" void apple_cast_composition_set_corners(bool iphone) {
    iphone_corners = iphone;
}

static float current_opacity = 1.0f;

extern "C" void apple_cast_composition_opacity(float opacity) {
    current_opacity = opacity;
    if (opacity_effect) {
        opacity_effect->SetOpacity(opacity);
        device->Commit();
    }
}
static ComPtr<IDXGISwapChain> current_chain;

extern "C" void apple_cast_composition_resize(int w, int h) {
    DXGI_SWAP_CHAIN_DESC dimensions;
    if (!device || !current_chain || FAILED(current_chain->GetDesc(&dimensions)) ||
        !dimensions.BufferDesc.Width || !dimensions.BufferDesc.Height) return;
    const int short_edge = std::min(w, h);
    const float radius = iphone_corners ? short_edge * (138.0f / 764.0f) :
                                        (float) std::min(26, short_edge / 10);
    clip->SetLeft(0.0f);
    clip->SetTop(0.0f);
    clip->SetRight((float) w);
    clip->SetBottom((float) h);
    clip->SetTopLeftRadiusX(radius);
    clip->SetTopLeftRadiusY(radius);
    clip->SetTopRightRadiusX(radius);
    clip->SetTopRightRadiusY(radius);
    clip->SetBottomLeftRadiusX(radius);
    clip->SetBottomLeftRadiusY(radius);
    clip->SetBottomRightRadiusX(radius);
    clip->SetBottomRightRadiusY(radius);
    // Window and swapchain sizes can update on different frames.
    const float factor = std::min((float) w / dimensions.BufferDesc.Width,
                                  (float) h / dimensions.BufferDesc.Height);
    scale->SetScaleX(factor);
    scale->SetScaleY(factor);
    video->SetOffsetX((w - dimensions.BufferDesc.Width * factor) / 2.0f);
    video->SetOffsetY((h - dimensions.BufferDesc.Height * factor) / 2.0f);
    device->Commit();
}

static guint report_adapter(gint64 luid, DXGI_ADAPTER_DESC1 *selected) {
    ComPtr<IDXGIFactory1> factory;
    if (FAILED(CreateDXGIFactory1(IID_PPV_ARGS(&factory)))) return 0;
    guint total = 0;
    for (UINT index = 0; ; index++) {
        ComPtr<IDXGIAdapter1> adapter;
        if (FAILED(factory->EnumAdapters1(index, &adapter))) break;
        DXGI_ADAPTER_DESC1 desc;
        if (FAILED(adapter->GetDesc1(&desc))) continue;
        if (!(desc.Flags & DXGI_ADAPTER_FLAG_SOFTWARE)) total++;
        const guint64 id = (static_cast<guint64>(static_cast<UINT>(desc.AdapterLuid.HighPart)) << 32) |
            desc.AdapterLuid.LowPart;
        if (static_cast<guint64>(luid) == id) *selected = desc;
    }
    return total;
}

static gchar *adapter_name(const DXGI_ADAPTER_DESC1 &desc) {
    return desc.Description[0] ? g_utf16_to_utf8(
        reinterpret_cast<const gunichar2 *>(desc.Description), -1, nullptr, nullptr, nullptr) : g_strdup("");
}

extern "C" int apple_cast_adapter_index(const char *wanted) {
    if (!wanted || !*wanted) return -1;
    ComPtr<IDXGIFactory1> factory;
    if (FAILED(CreateDXGIFactory1(IID_PPV_ARGS(&factory)))) return -1;
    for (UINT index = 0; ; index++) {
        ComPtr<IDXGIAdapter1> adapter;
        if (FAILED(factory->EnumAdapters1(index, &adapter))) return -1;
        DXGI_ADAPTER_DESC1 desc;
        if (FAILED(adapter->GetDesc1(&desc)) || (desc.Flags & DXGI_ADAPTER_FLAG_SOFTWARE)) continue;
        gchar *name = adapter_name(desc);
        bool match = g_strcmp0(name, wanted) == 0;
        g_free(name);
        if (match) return static_cast<int>(index);
    }
}

extern "C" void apple_cast_report_decoder(const char *decoder, gboolean hardware, const char *memory, gint64 luid) {
    DXGI_ADAPTER_DESC1 desc{};
    guint total = report_adapter(luid, &desc);
    gchar *name = adapter_name(desc);
    g_print("Apple Cast decoder\t%s\t%d\t%s\t%" G_GINT64_FORMAT "\t%u\t%s\n",
        decoder, hardware, memory, luid, total, name ? name : "");
    g_free(name);
}

static void report_render_adapter(IDXGISwapChain *chain) {
    ComPtr<ID3D12Device> gpu;
    if (FAILED(chain->GetDevice(IID_PPV_ARGS(&gpu)))) return;
    LUID id = gpu->GetAdapterLuid();
    gint64 luid = static_cast<gint64>((static_cast<guint64>(static_cast<UINT>(id.HighPart)) << 32) | id.LowPart);
    DXGI_ADAPTER_DESC1 desc{};
    guint total = report_adapter(luid, &desc);
    gchar *name = adapter_name(desc);
    if (name && *name) {
        g_print("Apple Cast graphics\t%" G_GINT64_FORMAT "\t%u\t%s\t%d\t%" G_GUINT64_FORMAT "\n",
            luid, total, name, !(desc.Flags & DXGI_ADAPTER_FLAG_SOFTWARE),
            static_cast<guint64>(desc.DedicatedVideoMemory / (1024 * 1024)));
    }
    g_free(name);
}

extern "C" bool apple_cast_composition_attach(HWND hwnd, void *source) {
    ComPtr<IDXGISwapChain> swapchain;
    swapchain.Attach(static_cast<IDXGISwapChain *>(source));
    DXGI_SWAP_CHAIN_DESC dimensions;
    if (FAILED(swapchain->GetDesc(&dimensions))) return false;
    if (!device) {
        if (FAILED(DCompositionCreateDevice(nullptr, IID_PPV_ARGS(&device))) ||
            FAILED(device->CreateTargetForHwnd(hwnd, TRUE, &target)) ||
            FAILED(device->CreateVisual(&root)) ||
            FAILED(device->CreateVisual(&video)) ||
            FAILED(device->CreateRectangleClip(&clip)) ||
            FAILED(device->CreateScaleTransform(&scale)) ||
            FAILED(device->CreateEffectGroup(&opacity_effect)) ||
            FAILED(opacity_effect->SetOpacity(current_opacity)) ||
            FAILED(root->SetEffect(opacity_effect.Get())) ||
            FAILED(root->SetBorderMode(DCOMPOSITION_BORDER_MODE_SOFT)) ||
            FAILED(root->SetBitmapInterpolationMode(DCOMPOSITION_BITMAP_INTERPOLATION_MODE_LINEAR)) ||
            FAILED(video->SetBitmapInterpolationMode(DCOMPOSITION_BITMAP_INTERPOLATION_MODE_LINEAR)) ||
            FAILED(root->SetClip(clip.Get())) ||
            FAILED(video->SetTransform(scale.Get())) ||
            FAILED(root->AddVisual(video.Get(), TRUE, nullptr)) ||
            FAILED(target->SetRoot(root.Get()))) {
            opacity_effect.Reset();
            scale.Reset();
            clip.Reset();
            video.Reset();
            root.Reset();
            target.Reset();
            device.Reset();
            return false;
        }
    }
    if (FAILED(video->SetContent(swapchain.Get()))) return false;
    current_chain = swapchain;
    report_render_adapter(swapchain.Get());
    RECT r;
    if (!IsIconic(hwnd) && GetClientRect(hwnd, &r))
        apple_cast_composition_resize(r.right, r.bottom);
    return true;
}

extern "C" void apple_cast_swapchain_retain(void *source) {
    static_cast<IDXGISwapChain *>(source)->AddRef();
}

extern "C" void apple_cast_swapchain_release(void *source) {
    static_cast<IDXGISwapChain *>(source)->Release();
}

extern "C" bool apple_cast_swapchain_matches(void *source, UINT width, UINT height) {
    DXGI_SWAP_CHAIN_DESC dimensions;
    return SUCCEEDED(static_cast<IDXGISwapChain *>(source)->GetDesc(&dimensions)) &&
        dimensions.BufferDesc.Width == width && dimensions.BufferDesc.Height == height;
}