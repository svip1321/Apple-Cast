#pragma once
#include <windows.h>
#include <commctrl.h>
#include <d3d11.h>
#include <dcomp.h>
#include <wrl/client.h>
#include <memory>
#include <map>
#include <stdexcept>
#include <string>
#pragma comment(lib,"comctl32.lib")
namespace openos_overlay {
inline int dockReserveDip=90;
using Microsoft::WRL::ComPtr;
inline void check(HRESULT h){if(FAILED(h))throw std::runtime_error("OpenOS composition layer HRESULT="+std::to_string(static_cast<unsigned long>(h)));}
struct Device {
 ComPtr<ID3D11Device> gpu;
 ComPtr<IDCompositionDevice> comp;
 Device(){
    auto create=[&](D3D_DRIVER_TYPE type){
        return D3D11CreateDevice(nullptr,type,nullptr,D3D11_CREATE_DEVICE_BGRA_SUPPORT,
            nullptr,0,D3D11_SDK_VERSION,gpu.ReleaseAndGetAddressOf(),nullptr,nullptr);
    };
    if(FAILED(create(D3D_DRIVER_TYPE_HARDWARE)))check(create(D3D_DRIVER_TYPE_WARP));
    ComPtr<IDXGIDevice> dx;check(gpu.As(&dx));
    check(DCompositionCreateDevice(dx.Get(),IID_PPV_ARGS(&comp)));
 }
 static std::shared_ptr<Device> acquire(){static thread_local std::weak_ptr<Device> w;auto p=w.lock();if(!p){p=std::make_shared<Device>();w=p;}return p;}
};
struct Host {
 std::shared_ptr<Device> device=Device::acquire();
 ComPtr<IDCompositionTarget> target;
 ComPtr<IDCompositionVisual> root,content,dock;
 HWND window;
 explicit Host(HWND h):window(h){check(device->comp->CreateTargetForHwnd(h,TRUE,&target));check(device->comp->CreateVisual(&root));check(target->SetRoot(root.Get()));check(device->comp->CreateVisual(&content));check(device->comp->CreateVisual(&dock));check(root->AddVisual(content.Get(),TRUE,nullptr));check(root->AddVisual(dock.Get(),FALSE,nullptr));check(root->SetBorderMode(DCOMPOSITION_BORDER_MODE_SOFT));}
 static std::shared_ptr<Host> acquire(HWND h){static thread_local std::map<HWND,std::weak_ptr<Host>> hosts;auto p=hosts[h].lock();if(!p){p=std::make_shared<Host>(h);hosts[h]=p;}return p;}
 void add(IDCompositionVisual* v){check(content->AddVisual(v,FALSE,nullptr));check(device->comp->Commit());}
 void addDock(IDCompositionVisual* v){check(dock->AddVisual(v,FALSE,nullptr));check(device->comp->Commit());}
 void remove(IDCompositionVisual* v)noexcept{if(v){content->RemoveVisual(v);dock->RemoveVisual(v);device->comp->Commit();}}
};
}
