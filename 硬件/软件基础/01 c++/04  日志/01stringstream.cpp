#include <iostream>
#include <string>
#include <sstream>
using namespace std;
int main(){
    {
        //stringstream格式输出
        
    }


    //stringstream基础用法
    {
        stringstream ss;
        ss<<"test stringstream:"<<100;
        ss<<true;
        cout<<ss.str()<<endl;
        ss<<boolalpha;
        ss<<hex;
        ss<<"\n"<<false<<100<<endl;
        cout<<ss.str()<<endl;
        ss<<noboolalpha;
        ss<<dec;
        ss<<"\n"<<100<<endl;
        cout<<ss.str()<<endl;
        ss.str("");//清空
        cout<<ss.str()<<endl;

       
    }
}
