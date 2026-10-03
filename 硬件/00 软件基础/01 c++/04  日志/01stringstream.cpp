#include <iostream>
#include <string>
#include <sstream>
using namespace std;
int main(){
    {
        //stringstream单行读取
        string data="test1 test2 test3\ntest4 test5 test6\ntest7 test8 test9";
        string line;
        stringstream ss(data); //词与词空格分隔
        for(;;){
              getline(ss,line);
              cout<<"line:"<<line<<endl;
              if(ss.eof())break;
        }
        

    }
    
    {
        //stringstream格式输入
        string data="test1 test2 test3";
        stringstream ss(data); //词与词空格分隔
        string tmp;
        ss>>tmp;cout<<tmp<<","; 
        ss>>tmp;cout<<tmp<<",";
        ss>>tmp;cout<<tmp<<",";
        cout<<endl;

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
