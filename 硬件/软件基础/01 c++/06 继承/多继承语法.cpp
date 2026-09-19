#include <iostream>
using namespace std;
class Base1 {
public:
    Base1(){
        m_A = 100;
    }
    int m_A;
};
class Base2 {
public:
    Base2(){
        m_A = 200;
    }
    int m_A;
};
//子类 需要继承base1和base2
class Son:public Base1, public Base2{
public:
    Son(){
        m_C = 300;
        m_D=400;
    }
    int m_C;
    int m_D;
};
void test01(){
    Son s;
    cout<<"size of Son = "<<sizeof(s)<<endl;
    //cout<<"Son下的m_A = "<<s.m_A<<endl; 当父类中出现同名成员 需要加作用域区分
    cout<<"Base1::m_A="<<s.Base1::m_A<<endl;
    cout<<"Base2::m_A="<<s.Base2::m_A<<endl;

    cout<<"Son下的m_C = "<<s.m_C<<endl;
    cout<<"Son下的m_D = "<<s.m_D<<endl;
}
int main(){
    test01();
    return 0;
}