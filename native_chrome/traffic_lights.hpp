#pragma once
#include "composition_overlay.hpp"
// Native caption controls with an optional fourth pin for the video
// window. Motion is submitted only on pointer/button state changes.
#include <windows.h>
#include <windowsx.h>
#include <d3d11.h>
#include <d2d1.h>
#include <dcomp.h>
#include <dcompanimation.h>
#include <wrl/client.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <limits>
#include <functional>
#include <memory>
#include <string>
#include <stdexcept>
#include <utility>
#pragma comment(lib,"dcomp.lib")
#pragma comment(lib,"d3d11.lib")
#pragma comment(lib,"dxgi.lib")
#pragma comment(lib,"d2d1.lib")
#pragma comment(lib,"user32.lib")

namespace openos {
enum class TrafficAction { Close, Minimize, MaximizeRestore, Pin };
template<bool Mirror>
class CaptionLights {
    template<class T> using Ptr=Microsoft::WRL::ComPtr<T>;
    using Callback=std::function<void(TrafficAction)>;
    static constexpr const wchar_t* ClassName=L"OpenOS.TrafficLights.1";
    static constexpr float W=Mirror?120.f:92.f,H=36.f,Tile=72.f,NativeScale=.5f,Radius=8.3f,Compact=.35f;
    static constexpr unsigned Count=Mirror?4:3;
    static float center(unsigned i){return 18.f+28.f*float(Mirror?(i+1)%4:i);}
    struct Motion {
        static constexpr unsigned Segments=8;
        struct Segment { float c0=0,c1=0,c2=0,c3=0; };
        std::array<Segment,Segments> curve{};
        float from=0,to=0;
        double start=0,duration=0;
        void assign(float v){from=to=v;start=duration=0;}
        const Segment& segment(double now,double& local)const{
            double phase=std::clamp((now-start)/duration,0.0,1.0);
            unsigned i=std::min(Segments-1,static_cast<unsigned>(phase*double(Segments)));
            local=(phase-double(i)/double(Segments))*duration;
            return curve[i];
        }
        float value(double now)const{
            if(duration<=0||now>=start+duration)return to;
            double t=0;const auto& s=segment(now,t);
            return float(double(s.c0)+t*(double(s.c1)+t*(double(s.c2)+t*double(s.c3))));
        }
        float velocity(double now)const{
            if(duration<=0||now>=start+duration)return 0.f;
            double t=0;const auto& s=segment(now,t);
            return float(double(s.c1)+t*(2.0*double(s.c2)+t*3.0*double(s.c3)));
        }
        static Motion spring(float startValue,float targetValue,float speed,double now,double length,double damping,
                             float low,float high){
            Motion m;m.from=startValue;m.to=targetValue;m.start=now;m.duration=length;
            const double omega=10.0/length,a=damping*omega;
            const double b=omega*std::sqrt(1.0-damping*damping);
            const double displacement=double(startValue)-double(targetValue);
            // Carry momentum from the currently submitted animation. Limit extreme
            // velocities when a new pointer target is very close or direction reverses.
            const double cap=6.0*std::abs(displacement)/length;
            const double initialV=std::clamp(double(speed),-cap,cap);
            const double sine=(initialV+a*displacement)/b;
            const double dt=length/double(Segments);
            std::array<double,Segments+1> y{},v{};
            for(unsigned i=0;i<=Segments;++i){
                double t=double(i)*dt, decay=std::exp(-a*t),c=std::cos(b*t),s=std::sin(b*t);
                double raw=double(targetValue)+decay*(displacement*c+sine*s);
                y[i]=std::clamp(raw,double(low),double(high));
                v[i]=raw==y[i]?decay*((b*sine-a*displacement)*c+(-b*displacement-a*sine)*s):0.0;
            }
            y.front()=double(startValue);y.back()=double(targetValue);v.back()=0.0;
            // Prevent a Hermite approximation from exceeding the extrema of the
            // physical samples (especially zero-sized retiring icons and opacity).
            // Shared knot slopes preserve C1 continuity at all segment boundaries.
            for(unsigned i=0;i<=Segments;++i){
                const double l=(i?y[i]-y[i-1]:y[1]-y[0])/dt;
                const double r=(i<Segments?y[i+1]-y[i]:y[Segments]-y[Segments-1])/dt;
                if(l*r<=0.0||v[i]*l<0.0)v[i]=0.0;
                else v[i]=std::clamp(v[i],-3.0*std::min(std::abs(l),std::abs(r)),3.0*std::min(std::abs(l),std::abs(r)));
            }
            for(unsigned i=0;i<Segments;++i){
                const double delta=y[i+1]-y[i];
                m.curve[i]={float(y[i]),float(v[i]),float((3.0*delta/dt-2.0*v[i]-v[i+1])/dt),
                    float((-2.0*delta/dt+v[i]+v[i+1])/(dt*dt))};
            }
            return m;
        }
        HRESULT submit(IDCompositionAnimation* animation,LARGE_INTEGER begin)const{
            HRESULT h=animation->SetAbsoluteBeginTime(begin);
            const double dt=duration/double(Segments);
            for(unsigned i=0;i<Segments&&SUCCEEDED(h);++i){
                const auto& s=curve[i];h=animation->AddCubic(double(i)*dt,s.c0,s.c1,s.c2,s.c3);
            }
            return SUCCEEDED(h)?animation->End(duration,to):h;
        }
    };
    static void check(HRESULT h){
        if(FAILED(h))throw std::runtime_error("TrafficLights HRESULT="+std::to_string(static_cast<unsigned long>(h)));
    }
    struct Resources {
        Ptr<ID3D11Device> gpu;
        Ptr<ID2D1Factory> factory;
        Ptr<IDCompositionDevice> comp;
        std::shared_ptr<openos_overlay::Device> shared;
        std::array<Ptr<IDCompositionSurface>,(Mirror?5:3)> circles;
        std::array<Ptr<IDCompositionSurface>,(Mirror?6:4)> glyphs;
        Ptr<IDCompositionSurface> capsule;
        Resources(){
            shared=openos_overlay::Device::acquire();gpu=shared->gpu;comp=shared->comp;
            check(D2D1CreateFactory(D2D1_FACTORY_TYPE_SINGLE_THREADED,factory.GetAddressOf()));
        }
        template<class Draw>
        Ptr<IDCompositionSurface> make(Draw draw,UINT width=UINT(Tile),UINT height=UINT(Tile)){
            // A second sampling scale keeps symbols smooth on large video hosts.
            constexpr float q=Mirror?2.f:1.f;
            if constexpr(Mirror){width*=2;height*=2;}
            Ptr<IDCompositionSurface> surface;
            check(comp->CreateSurface(width,height,DXGI_FORMAT_B8G8R8A8_UNORM,DXGI_ALPHA_MODE_PREMULTIPLIED,&surface));
            Ptr<IDXGISurface> dx;POINT offset{};check(surface->BeginDraw(nullptr,IID_PPV_ARGS(&dx),&offset));
            try{
                Ptr<ID2D1RenderTarget> r;
                const auto prop=D2D1::RenderTargetProperties(D2D1_RENDER_TARGET_TYPE_DEFAULT,
                    D2D1::PixelFormat(DXGI_FORMAT_B8G8R8A8_UNORM,D2D1_ALPHA_MODE_PREMULTIPLIED),96,96);
                check(factory->CreateDxgiSurfaceRenderTarget(dx.Get(),&prop,&r));
                r->BeginDraw();
                r->SetAntialiasMode(D2D1_ANTIALIAS_MODE_PER_PRIMITIVE);
                r->SetTransform(D2D1::Matrix3x2F::Translation(float(offset.x),float(offset.y)));
                r->PushAxisAlignedClip(D2D1::RectF(0,0,float(width),float(height)),D2D1_ANTIALIAS_MODE_ALIASED);
                r->Clear(D2D1::ColorF(0.f,0.f,0.f,0.f));
                if constexpr(Mirror)r->SetTransform(D2D1::Matrix3x2F::Scale(q,q)*D2D1::Matrix3x2F::Translation(float(offset.x),float(offset.y)));
                draw(r.Get());
                r->PopAxisAlignedClip();check(r->EndDraw());
            }catch(...){dx.Reset();surface->EndDraw();throw;}
            dx.Reset();check(surface->EndDraw());return surface;
        }
        IDCompositionSurface* pill(){
            if(!capsule)capsule=make([](ID2D1RenderTarget* r){
                D2D1::Matrix3x2F transform;r->GetTransform(&transform);
                r->SetTransform(D2D1::Matrix3x2F::Scale(2,2)*transform);
                Ptr<ID2D1SolidColorBrush> b;
                check(r->CreateSolidColorBrush(D2D1::ColorF(0xf7f8fa,.94f),&b));
                auto shape=D2D1::RoundedRect(D2D1::RectF(1,1,W-1,H-1),17,17);
                r->FillRoundedRectangle(shape,b.Get());
                b->SetColor(D2D1::ColorF(0xb4bdc8,.70f));
                r->DrawRoundedRectangle(shape,b.Get(),.7f);
            },UINT(2*W),UINT(2*H));
            return capsule.Get();
        }
        IDCompositionSurface* circle(unsigned i){
            if(!circles[i])circles[i]=make([&](ID2D1RenderTarget* r){
                static constexpr unsigned fill[]={0xff6058,0xfcbc2e,0x28c841,0x80bdff,0x276fd1};
                static constexpr unsigned edge[]={0xe4514a,0xdda123,0x19ad35,0x5197e1,0x1452ad};
                Ptr<ID2D1SolidColorBrush> b;check(r->CreateSolidColorBrush(D2D1::ColorF(fill[i]),&b));
                const D2D1_ELLIPSE e=D2D1::Ellipse(D2D1::Point2F(Tile*.5f,Tile*.5f),Radius/NativeScale,Radius/NativeScale);
                r->FillEllipse(e,b.Get());
                b->SetColor(D2D1::ColorF(edge[i],.88f));
                r->DrawEllipse(e,b.Get(),1.6f);
                b->SetColor(D2D1::ColorF(1.f,1.f,1.f,.12f));
                r->DrawEllipse(D2D1::Ellipse(D2D1::Point2F(Tile*.5f,Tile*.5f-1.f),Radius/NativeScale-2.f,Radius/NativeScale-2.f),b.Get(),1.f);
            });
            return circles[i].Get();
        }
        IDCompositionSurface* glyph(unsigned i,bool alternate){
            unsigned g=i==3?(alternate?5:4):(i==2&&alternate?3:i);
            if(!glyphs[g])glyphs[g]=make([&](ID2D1RenderTarget* r){
                static constexpr unsigned colours[]={0x76241f,0x805918,0x145c2a,0x145c2a,0x102e52,0xffffff};
                Ptr<ID2D1SolidColorBrush> b;check(r->CreateSolidColorBrush(D2D1::ColorF(colours[g]),&b));
                auto line=[&](float x,float y,float x2,float y2){
                    r->DrawLine(D2D1::Point2F(x,y),D2D1::Point2F(x2,y2),b.Get(),3.45f);
                };
                if(g==0){line(30,30,42,42);line(42,30,30,42);}
                else if(g==1)line(29,36,43,36);
                else if(g==4||g==5){
                    // Share the exact stroke with the cross, minus and arrows.
                    line(29,29,43,29);
                    line(32,29,31,38);line(40,29,41,38);
                    line(28,38,44,38);line(36,38,36,45);
                }
                else {
                    // Apple Cast: opposite corner arrows, reversing direction on restore.
                    for(float sign:{-1.f,1.f}){
                        const float tip=36.f+sign*(g==2?7.f:(Mirror?3.1f:1.7f));
                        const float y=Tile-tip;
                        const float step=sign*(g==2?-1.f:1.f);
                        const float leg=Mirror?(g==3?6.2f:7.4f):6.8f;
                        line(tip-step*1.725f,y,tip+step*leg,y);
                        line(tip,y+step*1.725f,tip,y-step*leg);
                        // Keep the two opposing brackets open on compact video buttons.
                        if constexpr(!Mirror)line(tip,y,tip+step*5.7f,y-step*5.7f);
                    }
                }
            });
            return glyphs[g].Get();
        }
    };
    struct Button{
        Ptr<IDCompositionVisual> group,glyph,disc;
        Ptr<IDCompositionScaleTransform> scale;
        Ptr<IDCompositionEffectGroup> effect;
        Motion magnification,opacity;
    };
    std::shared_ptr<Resources> res_;
    std::shared_ptr<openos_overlay::Host> host_;
    Ptr<IDCompositionVisual> root_,assembly_,capsuleVisual_;
    Ptr<IDCompositionScaleTransform> fit_,groupScale_;
    Ptr<IDCompositionEffectGroup> groupEffect_;
    Motion groupMotion_,revealMotion_;
    std::array<Button,Count> buttons_{};
    HWND parent_=nullptr,window_=nullptr,input_=nullptr;
    RECT bounds_{};
    Callback callback_;
    bool pinned_=false,reduceMotion_=false;
    bool visible_=false,maximized_=false,tracking_=false,hoverActive_=false,hideIdle_=false,previewMode_=false;
    float factor_=1.f,padX_=0.f,padY_=0.f,lastX_=-500.f;
    int pressed_=-1;float pressedX_=0.f,pressedY_=0.f;
    std::string error_;
    HRESULT motionError_=S_OK;
    static std::shared_ptr<Resources> acquire(){
        // Composition device and pre-rendered circle/glyph surfaces are shared by
        // controls on the same UI thread, not recreated for each application window.
        static thread_local std::weak_ptr<Resources> cache;
        auto p=cache.lock();if(!p){p=std::make_shared<Resources>();cache=p;}return p;
    }
    static LARGE_INTEGER stamp(){LARGE_INTEGER n{};QueryPerformanceCounter(&n);return n;}
    static double seconds(LARGE_INTEGER q){
        static const double f=[](){LARGE_INTEGER x{};QueryPerformanceFrequency(&x);return double(x.QuadPart);}();
        return double(q.QuadPart)/f;
    }
    static unsigned index(TrafficAction a){return static_cast<unsigned>(a);}
    void init(){
        res_=acquire();
        host_=openos_overlay::Host::acquire(parent_);
        check(res_->comp->CreateVisual(&root_));
        check(res_->comp->CreateScaleTransform(&fit_));
        check(root_->SetTransform(fit_.Get()));
        // Inherit linear sampling for the glyphs and their parent transforms.
        // The default nearest-neighbour mode aliases the 0.7 DIP outline at
        // fractional DPI and during the spring transition.
        check(root_->SetBitmapInterpolationMode(DCOMPOSITION_BITMAP_INTERPOLATION_MODE_LINEAR));
        check(root_->SetBorderMode(DCOMPOSITION_BORDER_MODE_SOFT));
        check(res_->comp->CreateVisual(&assembly_));check(res_->comp->CreateVisual(&capsuleVisual_));check(capsuleVisual_->SetContent(res_->pill()));
        constexpr float capsuleScale=Mirror?.25f:.5f;
        check(capsuleVisual_->SetTransform(D2D1::Matrix3x2F::Scale(capsuleScale,capsuleScale)));
        check(res_->comp->CreateScaleTransform(&groupScale_));check(groupScale_->SetCenterX(W));check(groupScale_->SetCenterY(0.f));check(assembly_->SetTransform(groupScale_.Get()));
        check(res_->comp->CreateEffectGroup(&groupEffect_));check(assembly_->SetEffect(groupEffect_.Get()));check(assembly_->AddVisual(capsuleVisual_.Get(),TRUE,nullptr));check(root_->AddVisual(assembly_.Get(),TRUE,nullptr));
        for(unsigned i=0;i<Count;++i){
            auto& b=buttons_[i];check(res_->comp->CreateVisual(&b.group));
            if constexpr(Mirror){
                check(res_->comp->CreateVisual(&b.disc));
                check(b.disc->SetContent(res_->circle(i==3&&pinned_?4:i)));
                check(b.disc->SetTransform(D2D1::Matrix3x2F::Scale(.5f,.5f)));
                check(b.group->AddVisual(b.disc.Get(),FALSE,nullptr));
            }else check(b.group->SetContent(res_->circle(i)));
            check(res_->comp->CreateScaleTransform(&b.scale));
            check(b.scale->SetCenterX(Tile*.5f));check(b.scale->SetCenterY(Tile*.5f));
            check(b.group->SetTransform(b.scale.Get()));
            check(b.group->SetOffsetX(center(i)-Tile*.5f));
            check(b.group->SetOffsetY(H*.5f-Tile*.5f));
            check(res_->comp->CreateVisual(&b.glyph));check(b.glyph->SetContent(res_->glyph(i,i==3?pinned_:maximized_)));
            if constexpr(Mirror)check(b.glyph->SetTransform(D2D1::Matrix3x2F::Scale(.5f,.5f)));
            check(res_->comp->CreateEffectGroup(&b.effect));check(b.glyph->SetEffect(b.effect.Get()));
            check(b.group->AddVisual(b.glyph.Get(),TRUE,b.disc.Get()));
            check(assembly_->AddVisual(b.group.Get(),FALSE,nullptr));
        }
        reset();check(res_->comp->Commit());
    }
    void reset(){
        pressed_=-1;hoverActive_=false;previewMode_=false;lastX_=-500.f;
        groupMotion_.assign(Compact);revealMotion_.assign(hideIdle_?0.f:1.f);
        if(groupScale_){groupScale_->SetScaleX(Compact);groupScale_->SetScaleY(Compact);}if(groupEffect_)groupEffect_->SetOpacity(hideIdle_?0.f:1.f);
        for(auto& b:buttons_){
            b.magnification.assign(NativeScale);b.opacity.assign(0.f);
            if(b.scale){b.scale->SetScaleX(NativeScale);b.scale->SetScaleY(NativeScale);}
            if(b.effect)b.effect->SetOpacity(0.f);
        }
    }
    template<class Setter>
    void animate(Motion& m,float to,LARGE_INTEGER begin,double duration,Setter set,
                 float low=std::numeric_limits<float>::lowest(),float high=std::numeric_limits<float>::max()){
        if(std::abs(m.to-to)<.0005f)return;
        double now=seconds(begin);
        Motion next;
        if(Mirror && reduceMotion_)next.assign(to);
        else next=Motion::spring(m.value(now),to,m.velocity(now),now,duration,.90,low,high);
        Ptr<IDCompositionAnimation> animation;
        HRESULT h=res_->comp->CreateAnimation(&animation);
        if(SUCCEEDED(h))h=(Mirror && reduceMotion_) ? animation->End(0,to) : next.submit(animation.Get(),begin);
        if(SUCCEEDED(h))h=set(animation.Get());
        if(SUCCEEDED(h))m=std::move(next);else motionError_=h;
    }
    void hover(float x,bool active,bool force=false){
        if(!res_)return;
        if(!force&&hoverActive_==active&&(!active||std::abs(x-lastX_)<.25f))return;
        hoverActive_=active;lastX_=x;
        const auto begin=stamp();double duration=active?.18:.23;
        animate(groupMotion_,active?1.f:Compact,begin,active?.24:.27,[&](IDCompositionAnimation* a){HRESULT h=groupScale_->SetScaleX(a);return FAILED(h)?h:groupScale_->SetScaleY(a);},Compact,1.03f);
        if(hideIdle_)animate(revealMotion_,active?1.f:0.f,begin,active?.19:.22,[&](IDCompositionAnimation* a){return groupEffect_->SetOpacity(a);},0.f,1.f);
        for(unsigned i=0;i<Count;++i){
            auto& b=buttons_[i];
            float dist=std::abs(x-center(i));
            float influence=active&&dist<34.f?.5f+.5f*std::cos(dist*3.14159265f/34.f):0.f;
            float scale=NativeScale*(1.f+.30f*influence);
            if(int(i)==pressed_)scale*=.88f;
            animate(b.magnification,scale,begin,duration,[&](IDCompositionAnimation* a){
                HRESULT h=b.scale->SetScaleX(a);return FAILED(h)?h:b.scale->SetScaleY(a);
            },.001f);
            animate(b.opacity,active?1.f:0.f,begin,duration,[&](IDCompositionAnimation* a){return b.effect->SetOpacity(a);},0.f,1.f);
        }
        res_->comp->Commit();
    }
    float xFor(LPARAM l)const{return (float(GET_X_LPARAM(l))-float(bounds_.left)-padX_)/factor_;}
    float yFor(LPARAM l)const{return (float(GET_Y_LPARAM(l))-float(bounds_.top)-padY_)/factor_;}
    bool inside(float x,float y)const{return x>=4.f&&x<=W-4.f&&y>=3.f&&y<=33.f;}
    int hit(float x,float y)const{
        if(!inside(x,y))return -1;
        float k=groupMotion_.value(seconds(stamp()));if(k<.05f||(hideIdle_&&revealOpacity()<.05f))return -1;
        x=W+(x-W)/k;y/=k;
        for(unsigned i=0;i<Count;++i){
            float dx=x-center(i),dy=y-H*.5f;
            if(dx*dx+dy*dy<=14.f*14.f)return int(i);
        }
        return -1;
    }
    void stopTracking(){
        if(window_&&tracking_){TRACKMOUSEEVENT t{sizeof(t),TME_CANCEL|TME_LEAVE,input_?input_:window_,0};TrackMouseEvent(&t);}
        tracking_=false;
    }
    static LRESULT CALLBACK wndProc(HWND h,UINT message,WPARAM w,LPARAM l,UINT_PTR id,DWORD_PTR data){
        auto* self=reinterpret_cast<CaptionLights*>(data);
        if(!self)return DefSubclassProc(h,message,w,l);
        if(message==WM_NCDESTROY){self->visible_=false;self->window_=self->parent_=nullptr;if(self->host_)self->host_->remove(self->root_.Get());RemoveWindowSubclass(h,wndProc,id);return DefSubclassProc(h,message,w,l);}
        if(!self->visible_)return DefSubclassProc(h,message,w,l);
        switch(message){
        case WM_NCHITTEST:{
            // Until the pill is visible the underlying video keeps its drag area.
            if constexpr(Mirror)if(self->hideIdle_ && self->revealOpacity()<.05f)return HTTRANSPARENT;
            POINT p{GET_X_LPARAM(l),GET_Y_LPARAM(l)};ScreenToClient(h,&p);
            if(!self->res_||!self->inside((float(p.x)-float(self->bounds_.left)-self->padX_)/self->factor_,(float(p.y)-float(self->bounds_.top)-self->padY_)/self->factor_))break;
            return HTCLIENT;
        }
        case WM_MOUSEMOVE:{
            if(self->previewMode_)break;
            if(!self->input_&&!self->tracking_){TRACKMOUSEEVENT t{sizeof(t),TME_LEAVE,h,0};self->tracking_=TrackMouseEvent(&t)!=FALSE;}
            const float x=self->xFor(l),y=self->yFor(l);const bool inside=self->inside(x,y);self->hover(x,inside);
            // Forwarding to WinForms would arm a second TrackMouseEvent on
            // the parent, which instantly fires LEAVE over the child.
            if(self->input_)return 0;
            break;
        }
        case WM_MOUSELEAVE:
            if(self->input_)break;
            [[fallthrough]];
        case WM_NCMOUSEMOVE:self->tracking_=false;if(!self->previewMode_)self->hover(0.f,false,true);break;
        case WM_LBUTTONDOWN:{
            const float x=self->xFor(l),y=self->yFor(l);if(!self->inside(x,y))break;self->pressed_=self->hit(x,y);self->pressedX_=x;self->pressedY_=y;
            if(self->pressed_>=0)SetCapture(h);
            self->hover(x,self->inside(x,y),true);return 0;
        }
        case WM_LBUTTONUP:{
            const float x=self->xFor(l),y=self->yFor(l);
            if(self->pressed_<0&&!self->inside(x,y))break;int i=self->pressed_;self->pressed_=-1;
            if(GetCapture()==h)ReleaseCapture();
            int hitIndex=self->hit(x,y);
            self->hover(x,self->inside(x,y),true);
            if(i>=0&&(i==hitIndex||(self->inside(x,y)&&std::hypot(x-self->pressedX_,y-self->pressedY_)<10.f))&&self->callback_){auto cb=self->callback_;cb(static_cast<TrafficAction>(i));}
            return 0; // callback may destroy the control
        }
        case WM_CAPTURECHANGED:
            self->pressed_=-1;self->hover(self->lastX_,self->hoverActive_,true);break;
        }
        return DefSubclassProc(h,message,w,l);
    }
    // Video is a foreign HWND. A near-transparent, rounded input-only child
    // forwards only the small caption hit region; all actual drawing remains in
    // the parent's composition tree. No redirection bitmap or painted caption.
    static LRESULT CALLBACK inputProc(HWND h,UINT msg,WPARAM wp,LPARAM lp){
        auto* self=reinterpret_cast<CaptionLights*>(GetWindowLongPtrW(h,GWLP_USERDATA));
        if(msg==WM_NCCREATE){self=static_cast<CaptionLights*>(reinterpret_cast<CREATESTRUCTW*>(lp)->lpCreateParams);SetWindowLongPtrW(h,GWLP_USERDATA,reinterpret_cast<LONG_PTR>(self));self->input_=h;}
        if(!self)return DefWindowProcW(h,msg,wp,lp);
        switch(msg){
          case WM_NCHITTEST:return HTCLIENT;
          case WM_MOUSEACTIVATE:return MA_ACTIVATE;
          case WM_ERASEBKGND:return 1;
          case WM_PAINT:{PAINTSTRUCT ps{};auto dc=BeginPaint(h,&ps);RECT r{};GetClientRect(h,&r);FillRect(dc,&r,static_cast<HBRUSH>(GetStockObject(BLACK_BRUSH)));EndPaint(h,&ps);return 0;}
          case WM_MOUSEMOVE:case WM_LBUTTONDOWN:case WM_LBUTTONUP:{
            if(msg==WM_MOUSEMOVE&&!self->tracking_){TRACKMOUSEEVENT t{sizeof(t),TME_LEAVE,h,0};self->tracking_=TrackMouseEvent(&t)!=FALSE;}
            POINT pt{GET_X_LPARAM(lp),GET_Y_LPARAM(lp)};MapWindowPoints(h,self->parent_,&pt,1);
            return SendMessageW(self->parent_,msg,wp,MAKELPARAM(pt.x,pt.y));
          }
          case WM_MOUSELEAVE:self->tracking_=false;if(!self->previewMode_)self->hover(0.f,false,true);return 0;
          case WM_NCDESTROY:self->input_=nullptr;SetWindowLongPtrW(h,GWLP_USERDATA,0);break;
        }return DefWindowProcW(h,msg,wp,lp);
    }
    void moveInput(){
        if(!input_)return;
        RECT r{bounds_.left+LONG(padX_),bounds_.top+LONG(padY_),bounds_.right-LONG(padX_),bounds_.bottom-LONG(padY_)};
        int w=r.right-r.left,h=r.bottom-r.top;
        if(w<=0||h<=0)return;
        auto region=CreateRoundRectRgn(0,0,w+1,h+1,h,h);if(region&&!SetWindowRgn(input_,region,FALSE))DeleteObject(region);
        SetWindowPos(input_,HWND_TOP,r.left,r.top,w,h,SWP_NOACTIVATE|SWP_NOOWNERZORDER|SWP_SHOWWINDOW);
    }
    void createInput(){
        WNDCLASSW c{};c.hInstance=GetModuleHandleW(nullptr);c.lpfnWndProc=inputProc;c.lpszClassName=L"OpenOS.CaptionInput.1";c.hCursor=LoadCursorW(nullptr,IDC_ARROW);
        if(!RegisterClassW(&c)&&GetLastError()!=ERROR_CLASS_ALREADY_EXISTS)throw std::runtime_error("caption input class failed");
        if(!CreateWindowExW(WS_EX_LAYERED|WS_EX_NOACTIVATE,c.lpszClassName,L"",WS_CHILD,0,0,1,1,parent_,nullptr,c.hInstance,this))throw std::runtime_error("caption input creation failed");
        if(!SetLayeredWindowAttributes(input_,0,1,LWA_ALPHA))throw std::runtime_error("caption input alpha failed");
    }
public:
    CaptionLights()=default;
    CaptionLights(CaptionLights const&)=delete;
    CaptionLights& operator=(CaptionLights const&)=delete;
    ~CaptionLights(){destroy();}
    bool show(HWND parent,RECT rect,Callback cb,bool maximized=false,bool hideIdle=false,bool overStream=false){
        if(!parent||!IsWindow(parent)||rect.right<=rect.left||rect.bottom<=rect.top)return false;
        if(window_&&parent_==parent){
            callback_=std::move(cb);move(rect);setMaximized(maximized);
            if(!visible_){host_->add(root_.Get());visible_=true;}if(input_)moveInput();
            return true;
        }
        destroy();parent_=parent;callback_=std::move(cb);maximized_=maximized;hideIdle_=hideIdle;
        try{
            window_=parent;
            if(!SetWindowSubclass(parent,wndProc,reinterpret_cast<UINT_PTR>(this),reinterpret_cast<DWORD_PTR>(this)))throw std::runtime_error("TrafficLights input subclass failed");
            init();if(overStream)createInput();move(rect);host_->add(root_.Get());visible_=true;return true;
        }catch(const std::exception& e){error_=e.what();destroy();return false;}
        catch(...){error_="Unknown TrafficLights initialization error";destroy();return false;}
    }
    void move(RECT rect){
        if(!window_||!res_||rect.right<=rect.left||rect.bottom<=rect.top)return;
        if(EqualRect(&rect,&bounds_)){if(input_)moveInput();return;}
        bounds_=rect;
        const LONG w=rect.right-rect.left,h=rect.bottom-rect.top;
        factor_=std::min(float(w)/W,float(h)/H);
        padX_=(float(w)-W*factor_)*.5f;padY_=(float(h)-H*factor_)*.5f;
        fit_->SetScaleX(factor_);fit_->SetScaleY(factor_);
        root_->SetOffsetX(float(rect.left)+padX_);root_->SetOffsetY(float(rect.top)+padY_);moveInput();
        res_->comp->Commit();
    }
    void setPinned(bool value){
        if constexpr(Mirror){
            if(!res_||pinned_==value)return;
            try{
                check(buttons_[3].disc->SetContent(res_->circle(value?4:3)));
                check(buttons_[3].glyph->SetContent(res_->glyph(3,value)));
                check(res_->comp->Commit());
                pinned_=value;
            }catch(const std::exception& e){error_=e.what();}
        }
    }
    void setReducedMotion(bool value){reduceMotion_=value;}
    // Events still go to the picture while the hidden controls are transparent.
    // Carry the first pointer position into the spring, even if it stops there.
    void revealFromVideo(bool active, int localX=-1, int localY=-1){
        if(tracking_ || pressed_>=0)return;
        float x=(float(localX)-padX_)/factor_, y=(float(localY)-padY_)/factor_;
        hover(inside(x,y)?x:-100.f,active);
    }
    void setMaximized(bool maximized){
        if(maximized_==maximized)return;
        maximized_=maximized;
        if(res_&&buttons_[2].glyph){
            try{check(buttons_[2].glyph->SetContent(res_->glyph(2,maximized_)));check(res_->comp->Commit());}
            catch(const std::exception& e){error_=e.what();}
        }
    }
    void hide(){
        if(!window_)return;
        leave();
        reset();if(input_)ShowWindow(input_,SW_HIDE);if(visible_&&host_)host_->remove(root_.Get());if(res_)res_->comp->Commit();visible_=false;
    }
    void destroy(){
        hide();if(input_&&IsWindow(input_))DestroyWindow(input_);if(window_&&IsWindow(window_))RemoveWindowSubclass(window_,wndProc,reinterpret_cast<UINT_PTR>(this));
        window_=parent_=nullptr;bounds_={};callback_={};
        for(auto& b:buttons_)b=Button{};
        fit_.Reset();groupScale_.Reset();groupEffect_.Reset();capsuleVisual_.Reset();assembly_.Reset();root_.Reset();host_.reset();res_.reset();visible_=false;
    }
    void leave(){
        stopTracking();
        // Windows itself captures the form during an edge resize. Do not
        // cancel that modal loop when the pointer leaves our hit area.
        bool release=pressed_>=0&&GetCapture()==window_;
        pressed_=-1;
        if(release)ReleaseCapture();
        hover(0.f,false);
    }
    void previewHover(TrafficAction action,bool active=true){
        if(index(action)>=Count)return;stopTracking();previewMode_=true;hover(center(index(action)),active,true);
    }
    RECT buttonRect(TrafficAction action)const{
        if(!window_||index(action)>=Count)return {};
        const float k=groupMotion_.value(seconds(stamp()));float cx=(W+(center(index(action))-W)*k)*factor_+padX_,cy=H*.5f*k*factor_+padY_;
        float radius=Radius*buttons_[index(action)].magnification.value(seconds(stamp()))/NativeScale*factor_*k;
        POINT a{LONG(std::round(cx-radius)),LONG(std::round(cy-radius))};
        POINT b{LONG(std::round(cx+radius)),LONG(std::round(cy+radius))};
        a.x+=bounds_.left;a.y+=bounds_.top;b.x+=bounds_.left;b.y+=bounds_.top;ClientToScreen(window_,&a);ClientToScreen(window_,&b);return {a.x,a.y,b.x,b.y};
    }
    float assemblyScale()const{return groupMotion_.value(seconds(stamp()));}
    float revealOpacity()const{return revealMotion_.value(seconds(stamp()));}
    HWND hwnd()const{return window_;}
    bool visible()const{return visible_;}
    const std::string& error()const{return error_;}
    HRESULT motionError()const{return motionError_;}
};
using TrafficLights = CaptionLights<false>;
using VideoLights = CaptionLights<true>;
} // namespace openos
