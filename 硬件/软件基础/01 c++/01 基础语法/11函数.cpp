#include <iostream>
using namespace std;
//函数定义
//返回值类型 函数名（形参类型 变量名， ...）{}
bool View(int index){
    cout<<"call View("<<index<<")"<<endl;
    return true;
}
//函数参数  形参  实参
//参数可以是0到多个  逗号隔开
//void无参数 void 可以省略
void Testvoid(){
    cout<<"call Testvoid()"<<endl;
}
//形参w和h 实参复制给形参
//栈区生成形参变量，
void Setsize(int w,int h){
    
    w+=1;
    cout<<":"<<h<<endl;
    cout<<(long long)&w<<":"<<(long long)&h<<endl;

}
//返回值 只能有0~1个
int GetWidth(){
    int w=1024; //栈区变量
    return w;   //类似break 复制w的变量的值给返回值变量
    w++;//不会运行
}
//c++11 自动推导返回值
auto GetPosX(){
    return 100;
}

//全局变量 进入main函数前申请空间
int gcount =0;

//生命周期是全局 作用域仅限于本文件
//静态全局变量 进入main函数前申请空间
static int scount=0;

int TestVer(int x,int y){ //局部变量 x，y
  //局部静态变量  生命周期是全局 作用域仅限于本函数
    static int count=0; //第一次运行时申请空间

    gcount++; //可以访问全局变量
    scount++; //本文件可以访问静态全局变量
    count++; //本函数可以访问局部静态变量
    
    cout<<"cout="<<count<<endl;
    cout<<"gcount="<<gcount<<endl;
    cout<<"scount="<<scount<<endl;
    int re=x+y;
    return re; 
    
}

int main(){
    auto width=GetWidth();
    cout<<"width="<<width<<endl;

    int w{1920};
    int h{1080};
    cout<<(long long)&w<<":"<<(long long)&h<<endl;
    Setsize(w,h);
    auto re= View(100); //实参
    cout<<"re="<<re<<endl;
    Testvoid();
    TestVer(1,2);
    TestVer(3,4);
    TestVer(5,6);
    
}