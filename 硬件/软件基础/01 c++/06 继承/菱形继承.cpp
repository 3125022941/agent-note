#include <iostream>
using namespace std;
class Animal{
public:
    int m_Age;
};
class Sheep:public Animal{};
class Tuo:public Animal{};
class sheepTuo:public Sheep,public Tuo{};

void test01(){
    SheepTuo st; 
    st.m_Age = 100;
}
int main(){
    test01();
    return 0;
}