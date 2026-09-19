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

void test01(){
    int a=10;
    int b=20;
    swapInt(a,b);
    cout<<"a="<<a<<endl;
    cout<<"b="<<b<<endl;

}
int main(){
    test01();
    return 0;
}
