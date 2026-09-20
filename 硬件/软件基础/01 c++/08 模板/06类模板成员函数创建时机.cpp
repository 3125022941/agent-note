#include <iostream>
using namespace std;

class Person1{
public:
    void showPerson1(){
        cout<<"Person1 show"<<endl;
    }
};
class Person2{
public:
    void showPerson2(){
        cout<<"Person2 show"<<endl;
    }
};
template<class T>
class MyClass{
public:
    T obj;
    //类模板中的成员函数
    void func1(){
        obj.showPerson1();
    }
    void func2(){
        obj.showPerson2();
    }
};
void test01(){
    MyClass<Person1>mc1;
    mc1.func1();
    //mc1.func2(); //取消注释会报错：Person1没有showPerson2
    //因为 func2 从未被调用，编译器根本没创建它的代码
}
int main(){
    test01();
    return 0;
}
