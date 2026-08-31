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
        //cout<<"您输入的命令是:"<<endl<<command<<endl;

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
        
        else if(action=="get"){
            for(int i=0;i<keys.size();i++){
                if(keys[i]==key){
                    cout<<values[i]<<endl;
                }
            }
        }
        else if (action=="delete"){
            for(int i=0;i<keys.size();i++){
                if(keys[i]==key){
                    keys.erase(keys.begin()+i);
                    values.erase(values.begin()+i);
                    cout<<"删除成功"<<endl;
                    break;
                }
            }
        }
      
    }
    return 0;
}