#include <iostream>
using namespace std;
//指针和引用作为参数  减少复制
void TestParaPtr(const int *x,const int *y){ //参数是指针，接受地址&x
    cout<<"TestParaPtr:"<<*x<<":"<<*y<<endl; //解引用，值
    cout<<"addr:"<<x<<":"<<y<<endl; //打印地址
}

//复制x，y一份给函数内的形参
//形参和实参是两个不同的变量，只是值相同，地址不同
void TestPara(const int x,const int y){ 
    cout<<"TestPara:"<<x<<":"<<y<<endl;
    cout<<"addr:"<<&x<<":"<<&y<<endl;
}

//引用作为参数  减少复制
//形参和实参是同一个变量，只是值不同，地址相同
void TestParaRef(int &x,int &y){
    cout<<"TestParaRef:"<<x<<":"<<y<<endl;
    cout<<"addr:"<<&x<<":"<<&y<<endl;
}
//2 使用引用和指针，实现返回多参数
void GetPosPtr(int*x,int*y){
    *x=800;
    *y=600;
}

void GetPosRef(int&x,int&y){
    x=800;
    y=600;
}

int main(){
    int x=1920;
    int y=1080;
    cout<<"addr:"<<&x<<":"<<&y<<endl;
    cout<<"main:"<<x<<":"<<y<<endl;
    
    TestParaPtr(&x,&y); //
    TestPara(x,y);
    TestParaRef(x,y);
    GetPosPtr(&x,&y);
    cout<<"GetPosPtr:"<<x<<":"<<y<<endl;
    GetPosRef(x,y);
    cout<<"GetPosRef:"<<x<<":"<<y<<endl;



  
}