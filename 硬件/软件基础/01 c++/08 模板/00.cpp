#include <iostream>
using namespace std;
//两个整型交换函数
void swapInt(int &a,int &b){
    int temp=a;
    a=b;
    b=temp;
}
//交换两个浮点型函数
void swapFloat(float &a,float &b){
    float temp=a;
    a=b;
    b=temp;
}
//函数模板
// template <typename T>//声明一个模板，告诉编译器后面不要报错，T是一个通用数据类型
template<class T> //typename可以替换成class

void mySwap(T &a,T &b){
    T temp=a;
    a=b;
    b=temp;
}
//1.自动类型推导,必须推导出一致的数据类型T才可以使用


void test01(){
    int a=10;
    int b=20;
    //swapInt(a,b);
    // //1.自动类型推导
    // mySwap(a,b);
    //char c='c'; mySwap(a,c); 错误，char和int类型不一致，不能交换
    
    // //2.显示类型推导
    // mySwap<int>(a,b);
    // cout<<"a="<<a<<endl;
    // cout<<"b="<<b<<endl;

}
//2.模板必须要确定出T的数据类型，才可以使用
template<class T>
void func(){
    cout<<"func调用"<<endl;
}
void test02(){
    func<int>();

}
int main(){
    test01();
    test02();
    return 0;
}
