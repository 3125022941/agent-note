#include <iostream>
using namespace std;
//1.指定传入类型
template<class T1,class T2>
class Person{
public:
    Person(T1 name,T2 age){
        this->m_Name=name;
        this->m_Age=age;
    }
    T1 m_Name;
    T2 m_Age;
}
//2.参数模板化
//3.整个类模板化
int main(){
    
    return 0;
}