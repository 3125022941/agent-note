#include <iostream>
using namespace std;

class Person1{
public:
    void showPerson(){
        cout<<"name:"<<this->m_Name<<"age:"<<this->m_Age<<endl;
    }
};
class Person2{
public:
    void showPerson(){
        cout<<"name:"<<this->m_Name<<"age:"<<this->m_Age<<endl;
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
}
void test01(){
    MyClass<Person1>mc1;
    mc1.func1();
    //mc1.func2();

}
int main(){
    test01();
    return 0;
}