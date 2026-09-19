#include <iostream>
using namespace std;

class Animal{
public:
    void speak(){
        cout<<"动物在说话"<<endl;
    }
};
class Cat :public Animal{
    
};