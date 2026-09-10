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
int main(){
    MyClass mc; //创建对象的时候调用
    MyClass mc2;
    getchar();
}//
