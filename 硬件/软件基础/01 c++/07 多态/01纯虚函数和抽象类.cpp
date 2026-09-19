#include <iostream>
using namespace std;
//纯虚函数和抽象类
class Base{
public:
    //纯虚函数
    //只要有一个纯虚函数，这个类称为抽象类
    //
    virtual void func()=0;
};