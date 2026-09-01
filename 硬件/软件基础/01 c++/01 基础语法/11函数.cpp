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
    int w=1024;
    return 1024;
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
    
}