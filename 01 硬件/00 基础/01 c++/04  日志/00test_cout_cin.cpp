#include <iostream>
#include<iostream>
#include <string>
#include <cstring>

using namespace std;
int main()
{
    for(;;){
        cout<<"请输入数字:"<<flush;
        string line;
        int x{0};
        cin>>x;  //从键盘输入里读一个整数，存进int变量x
        //if(cin.rdsstate()==std::ios_base::failbit)
        //
        if(cin.fail()){
            cin.clear();//恢复状态为正常
            getline(cin,line);
            cout<<"cin fail:"<<line<<endl;
            
            continue;
        }
        cout<<"x:"<<x<<endl;
    }
    //单个字符输入get
    string cmd;
    for(;;){
        char c=cin.get();
        if(c=='\n'||c==';'){
            cout<<"cmd:"<<cmd<<endl;
            cmd="";
            continue;
        }
        cmd+=c;
        //cout<<c<<flush;
    }


    for(;;){
    //单行输入getline
    string line;
    getline(cin,line); //读取整行输入，存进string变量line
    cout<<"line:"<<line<<endl;

    cout<<"line:"<<line<<endl;

    char buf[1024]{};
    cout<<">>";
    cin.getline(buf,sizeof(buf)-1);
    cout<<"recv:"<<buf<<endl;
    cout<<buf<<endl;
    if(strstr(buf,"exit"))
    {
        break;
    }
    }



   //cout标准输出ostream
    cout<<"test cout" <<endl;
    cout<<100<<endl;  //默认十进制输出
    cout<<oct<<100<<endl;  //下面都用八进制输出
    cout<<100<<endl;
    cout<<hex<<100<<endl; //十六进制输出
    cout<<dec<<100<<endl; //默认十进制输出
    
    cout<<true<<":"<<false<<endl;
    cout<<boolalpha<<true<<":"<<false<<endl;
    
    //cout无格式输入
    cout.put('A').put('B');
    cout.put('C');
    cout.put(68);
    cout.write("123",3); //输出123
    string str="teststring";
    cout.write(str.c_str(),str.size()); //输出teststring
    cout<<flush;//刷新缓冲区
    
    //cerr标准错误输出 无缓冲 stderr 2
    //test_cout_cin.exe>1.txt
    //test_cout_cin.exe>log.txt2>&1
    cerr<<"test cerr 001\n";

 

}