#include <iostream>
using namespace std;
//继承中同名静态函数处理方式
class Base {
public:
    static int m_A;
};
int Base::m_A = 100;

class Son::public Base{
public:
    static int m_B;
};
int Son::m_B = 200;

//同步