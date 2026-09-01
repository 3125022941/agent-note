#include <iostream>
using namespace std;
int main(){
    int x={20};
    cout<<"=======x========="<<endl;
    cout<<x<<endl;
    cout<<&x<<endl;
    //定义指针变量
    int *p{&x}; //p存放了x的内存地址
    cout<<"=======p========="<<endl;
    cout<<*p<<endl; //存放内存地址中的值=x
    cout<<p<<endl;  //存放的指针=&x
}