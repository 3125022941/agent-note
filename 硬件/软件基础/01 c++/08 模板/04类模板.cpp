#include<iostream>
using namespace std;
#include<string>

template<class NameType,class AgeType>
class Person
{
public:
    Person(NameType name,AgeType age){
        this->m_Name=name;
        this->m_Age=age;    
    }
    NameType m_Name;
    AgeType m_Age;
};





int main(){

}