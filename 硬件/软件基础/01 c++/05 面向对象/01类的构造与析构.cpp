#include <iostream>
using namespace std;
class MyClass{
    public:
    //构造函数 函数名是类名
    MyClass(){
        cout<<"create MyClass"<<endl; 
    }
    //析构函数
    ~MyClass(){
        cout<<"destroy MyClass"<<endl; 
    }
};
//MyClass::MyClass(){}
MyClass mcg;//全局对象 构造在main之前调用
int main(){
    cout<<"begin main"<<endl;
    static MyClass mcs;
    {
    MyClass mc; //创建对象的时候调用
    MyClass mc2;
    getchar();
    }//出了作用域 调用栈区对象的析构
    getchar();
}
