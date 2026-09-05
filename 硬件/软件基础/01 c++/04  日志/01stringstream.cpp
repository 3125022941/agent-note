#include <iostream>
#include <string>
#include <sstream>
using namespace std;
int main(){
    //stringstream基础用法
    {
        stringstream ss;
        ss<<"test stringstream:"<<100;
        ss<<true;
        cout<<ss.str()<<endl;
        ss<<boolalpha<<false;
        cout<<ss.str()<<endl;
    }
}
