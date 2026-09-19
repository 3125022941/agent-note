#include <iostream>
using namespace std;
class Animal{
public:
    int m_Age;
};
//利用虚继承解决菱形继承问题
//继承之前加关键字 virtual
//Animal叫虚基类
class Sheep:virtual public Animal{};
class Tuo:virtual public Animal{};
class SheepTuo:public Sheep,public Tuo{};
//vbptr 虚基指针
//每个虚基类都有一个vbptr 指向虚基类的指针
//SheepTuo 有两个vbptr 分别指向 Sheep 和 Tuo
void test01(){
    SheepTuo st; 
    st.Sheep::m_Age=18;
    st.Tuo::m_Age=28;
    //当菱形继承中 子类的成员变量与父类的成员变量同名时
    //需要使用作用域解析符来区分
    cout<<"st.Sheep::m_Age="<<st.Sheep::m_Age<<endl;
    cout<<"st.Tuo::m_Age="<<st.Tuo::m_Age<<endl;
    
    
}
int main(){
    test01();
    return 0;
}