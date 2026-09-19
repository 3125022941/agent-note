#include <iostream>
using namespace std;
//继承中同名静态函数处理方式
class Base {
public:
    static int m_A;
};
int Base::m_A = 100;

class Son : public Base {
public:
    static int m_B;
};
int Son::m_B = 200;

//同步静态成员属性
void test01(){
    //1.通过对象访问
    Son s;
    cout<<"Son下的m_A = "<<s.m_A<<endl;
    cout<<"Base下的m_A = "<<s.Base::m_A<<endl;
    //2.通过类名访问
    cout<<"Son下的m_B = "<<Son::m_B<<endl;
    cout<<"Base下的m_A = "<<Base::m_A<<endl;
}
//同名静态成员函数
int main(){
    test01();
    return 0;
}
