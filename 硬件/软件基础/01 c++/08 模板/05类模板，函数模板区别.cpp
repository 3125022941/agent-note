#include <iostream>
using namespace std;
#include<string>

template<class NameType,class AgeType>
class Person{
public:
    Person(NameType name,AgeType age){
        this->m_Name=name;
        this->m_Age=age;    
    }
    void showPerson(){
        cout<<"name:"<<this->m_Name<<"age:"<<this->m_Age<<endl;
    }
    NameType m_Name;
    AgeType m_Age;

};
//1.类模板没有自动类型推导使用方式
void test01(){
    //Person p("孙悟空",18); 错误
    Person<string,int>p1("孙悟空",18);
    p1.showPerson();
    
}
//2.类模板在模板参数列表中可以有默认参数
void test02(){
    Person<string,int>p2("悟空",183);
    p2.showPerson();
}
int main(){
    test01();
    test02();
    return 0;
}