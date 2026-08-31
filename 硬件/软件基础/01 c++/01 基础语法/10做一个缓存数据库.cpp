#include <iostream>
#include<string>
#include<sstream>
#include<vector>
using namespace std;
int main(){
    string command;
    vector<string> keys;
    vector<string> values;
    while(true){
        cout<<"请输入命令:";
        getline(cin,command);//从键盘读一整行，存到 command 里
        cout<<"您输入的命令是:"<<endl<<command<<endl;

        stringstream ss (command); //一个词一个词读取的容器ss
        
        string action;
        string key;
        string value;
        
        ss >> action>>key>>value; //空格分隔
        
        // cout<<"操作:"<<action<<endl;
        // cout<<"键:"<<key<<endl;
        // cout<<"值:"<<value<<endl;
        if(action=="insert"){
            keys.push_back(key);
            values.push_back(value);
            cout<<"插入成功"<<endl;
        }
      
    }
    return 0;
}