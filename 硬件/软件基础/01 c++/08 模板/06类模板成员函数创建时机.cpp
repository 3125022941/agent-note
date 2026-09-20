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
}
int main(){
    
    return 0;
}