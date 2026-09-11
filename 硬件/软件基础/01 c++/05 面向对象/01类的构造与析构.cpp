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
    int index(){return index_;}
private: //不要开放任何成员变量到public
    //1默认成员初始化器
    int index_{0};
};
//MyClass::MyClass(){}
MyClass mcg;//全局对象 构造在main之前调用
int main(){
    cout<<"begin main"<<endl;
    //堆区 动态内存构造析构测试
    cout<<"堆区 动态内存xi";
    {
        //创建动态对象
        MyClass *mcp1=new MyClass();
        delete mcp1 ; //调用析构函数
        mcp1=nullptr;
        
    }
    //栈区构造析构测试
    static MyClass mcs; //静态局部 构造在第一次执行到此行代码
    {
    MyClass mc; //创建对象的时候调用
    MyClass mc2;
    getchar();
    }//出了作用域 调用栈区对象的析构
    getchar();
}
