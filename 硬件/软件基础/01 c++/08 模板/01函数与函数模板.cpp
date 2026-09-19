#include <iostream>
using namespace std;
//1.普通函数调用可以发生隐式类型转换
//2.函数模板 用自动类型推导，不可以发生隐式类型转换
//3.函数模板 用显示指定类型，可以发生隐式类型转换

//普通函数
int myAdd(int a,int b){
    return a+b;
}
//函数模板
template<class T>
T myAdd2(T a,T b){
    return a+b;
}

void test01(){
    int a=10;
    int b=20;
    char c='c'; //a：97 c：99
    cout<<myAdd(a,c)<<endl;
    //自动类型推导 不会发生隐式类型转换
    cout<<myAdd2(a,b)<<endl;
    //cout<<myAdd2(c,b)<<endl; //错误
    //显示指定类型 会发生隐式类型转换
    cout<<myAdd2<int>(a,c)<<endl;
}
int main(){
    test01();
    return 0;

}