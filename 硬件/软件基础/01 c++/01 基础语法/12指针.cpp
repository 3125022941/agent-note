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
    cout<<p<<endl;  //存放的指针=&x  打印p存的内容=x的地址
    cout<<&p<<endl; //指针变量p本身也在栈区分配  打印p自己这个变量所在新地址
    (*p)++; //解引用得到值x，x++
    cout<<"x="<<x<<endl;
    cout<<"*p="<<*p<<endl; //还是x的地址

    //引用 别名 引用本身不占用内存
    int& ref{x}; //必须初始化
    cout<<"==========ref========="<<endl;
    cout<<ref<<endl;
    cout<<&ref<<endl; //引用变量ref自己也在栈区分配  打印ref自己这个变量所在新地址
    ref++;
    cout<<"ref++x="<<x<<endl;
}