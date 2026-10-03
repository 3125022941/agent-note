#include <iostream>
using namespace std;
//纯虚函数和抽象类
class Base{
public:
    //纯虚函数
    //只要有一个纯虚函数，这个类称为抽象类
    //抽象类特点：
    //1.无法实例化对象
    //2.抽象类的子类 必须要重写父类中的纯虚函数 否则也属于抽象类
    virtual void func()=0;
};
class Son:public Base{
public:
    virtual void func(){
        cout<<"func"<<endl;
    }
};
void test01(){

    //Base b; //错误 无法实例化抽象类对象
    //new Base
    Son s;//子类必须重写父类中的纯虚函数 否则无法实例化
    Base *base=new Son; //让父类指针指向子类对象
    base->func(); //(*base).func() 
    (*base).func();//func纯虚函数所以是&Son::func执行的是Son重写后的func
}
int main(){
    test01();
    return 0;
}