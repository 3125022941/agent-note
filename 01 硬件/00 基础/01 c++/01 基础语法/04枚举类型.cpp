#include <iostream>
using namespace std;
//传统枚举类型
enum 枚举类型名{
    枚举值1,//默认0
    枚举值2,
    枚举值3=1000,
};
enum Status{
    PLAY,
    PAUSE,
    STOP,
    END,
};
//c++11 之后支持的枚举类型
enum class LogLevel{
    DEBUG,
    INFO,
    WARNING,
    ERROR,
    FATAL,
};

int main(){
    枚举类型名 ev1{枚举值1};
    cout << ev1 << endl;
    cout<<"枚举值2="<<枚举值2<<endl;
    cout<<"枚举值3="<<枚举值3<<endl;

    Status status{STOP};
    if(status==STOP){
        cout<<"status="<<status<<endl;
    }
    if (status==PLAY){
        cout<<"Playing"<<endl;
    }

    //c++11 之后
    LogLevel level{LogLevel::DEBUG};
    cout<<"level="<<(int)level<<endl;
    cout<<(int)LogLevel::FATAL<<endl;
    level=LogLevel::FATAL;
    if (LogLevel::FATAL==level){
        cout<<"FATAL"<<endl;
    }
    LogLevel confLevel{LogLevel::INFO}; //设置显示的最小日志级别
    if(level>=confLevel){
        cout<<"log view"<<endl;
    }
    return 0;   
}