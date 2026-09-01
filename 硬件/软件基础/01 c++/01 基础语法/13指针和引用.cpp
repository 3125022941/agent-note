#include <iostream>
using namespace std;
//指针和引用作为参数  减少复制
void TestParaPtr(const int*x,const int *y){ //参数是指针，接受地址&x
    cout<<"TestParaPtr:"<<*x<<":"<<*y<<endl; //解引用，值
    cout<<"addr:"<<x<<":"<<y<<endl; //打印地址
}
void TestPara(const int x,const int y){
    cout<<"TestPara:"<<x<<":"<<y<<endl;
    cout<<"addr:"<<&x<<":"<<&y<<endl;
}
int main(){
    int x=1920;
    int y=1080;
    cout<<"addr:"<<&x<<":"<<&y<<endl;
    TestPara(x,y);
    TestParaPtr(&x,&y); //  
}