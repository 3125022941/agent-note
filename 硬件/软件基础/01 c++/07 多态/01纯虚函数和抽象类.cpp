#include <iostream>
using namespace std;
//纯虚函数和抽象类
class Base{
public:
    //纯虚函数
    //只要有一个纯虚函数，这个类称为抽象类
    //抽象类特点：
    //1.无法实例化对象
    virtual void func()=0;
};
void test01(){

    //Base b; //错误 无法实例化抽象类对象
    //new Base 
}