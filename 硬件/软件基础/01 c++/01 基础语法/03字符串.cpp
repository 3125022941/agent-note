#include <iostream>
#include<string>
using namespace std;
int main(){
    //字符串的初始化和赋值
    string str1={"test string 001"};
    cout<<"str1:"<<str1<<endl;
    str1="test 2";
    string str2{str1};
    cout<<"str2="<<str2<<endl;
    string str3;//默认空串
    str3=str1;
    cout<<"str3="<<str3<<endl;
    str1="test3";
    cout<<str2<<"\n"<<str3<<"\n";

    //字符串长度获取
    string str4="123456789";
    cout<<"str4.size()="<<str4.size()<<endl; //不包括\0
    
    string str5="一二三四五";
    cout<<"str5.size()="<<str5.size()<<endl;

    //截断字符串 
    //substr返回的是一个string
    //off偏移位置 截断的起始位置 从0开始
    //1是
    cout<<"str.substr(1)="<<str4.substr(1)<<endl;//从第二字符截取到结尾处
    cout<<"str4.substr(1,5)="<<str4.substr(1,5)<<endl;//从第二字符截取5个字符
    
    //字符串判断
    string strif;
    if(strif.empty()){
        cout<<"strif is empty"<<endl;
    }
    if (strif.size()==0){
        cout<<"strif.size() == 0"<<endl;
    }
    if(strif==""){
        cout<<"strif == \"\""<<endl;
    }
    strif="test";
    if(strif=="test"){
        cout<<"test"<<endl;
    }
    if(strif!="test2"){
        cout<<"!test2"<<endl;
    }
    string strif2="if2";
    if(strif==strif2){ //比较两个字符串内容
        cout<<"strif==strif2"<<endl;
    }else{
        cout<<"strif!=strif2"<<endl;
    }
    
    //字符串和数字的转换
    //字符串转化为数字
    auto i1 =stoi("1234");
    cout<<"i1="<<i1<<endl;
    cout<<stof("123.f")<<endl;
    cout<<stod("123.456")<<endl;
    cout<<stoll("-1231231233")<<endl;
    //数字转化为字符
    auto pi = to_string(1234);
    cout<<"pi="<<pi<<endl;
    cout<<to_string(1024)<<endl;

    //字符串拼接
    string log;
    string txt="login system";
    string user="xcj";
    int threadid =1023;
    log=user+":"+txt+":"+to_string(threadid);
    cout<<"log="<<log<<endl;
    log="[debug]"+log;
    log+=";";
    cout<<"log="<<log<<endl;

    //查找和替换
    string strfind="test for find [user] login system";
    auto pos=strfind.find("[test]");//查找成功返回位置
    if(pos==string::npos){ //没找到
        cout<<"[test] not found"<<endl;
    }
    string key{"[user]"};
    pos=strfind.find(key);
    cout<<strfind<<endl;
    if(pos!=string::npos){
        cout<<"find"<<key<<":"<<pos<<endl;
        cout<<strfind.substr(pos)<<endl;
        cout<<strfind.substr(pos+key.size())<<endl;

        //替换字符串 不改变原字符串
        //1 被替换字符的替换位置
        //2 要被替换掉的内容长度
        //3 要替换为的字符串
        auto rep=strfind.replace(pos,key.size(),"root");
        cout<<"rep:"<<rep<<endl;
    }
}