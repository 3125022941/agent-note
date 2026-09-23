#include <iostream>
using namespace std;
#include <string>

void test01(){
    string str="abcdef";

    string subStr=str.substr(1,3);
    cout<<"subStr="<<subStr<<endl;
}

int main(){
    test01();
    return 0;
}