#include <iostream>
using namespace std;

class Animal{
public:
    void speak(){
        cout<<"动物在说话"<<endl;
    }
};
class Cat :public Animal{
public:
    void speak(){
        cout<<"猫在说话"<<endl;
    }
};
//执行说话的函数
void doSpeak(Animal& a){
    a.speak();
}
void test01(){
    Cat cat;
    doSpeak(cat);
}
int main(){
    test01();
    return 0;
}