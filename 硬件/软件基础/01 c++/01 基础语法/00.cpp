#include <iostream>
using namespace std;

//变量 int 四个字节，
//定义一个int 类型变量,如果不给初始化值，那x不确定
int main() {
    int x{100}; //申请了四个字节，初始化为100
    cout << x << endl;
    cout << "x的地址为：" << &x << endl;

    int z{200};
    cout << "z的地址为：" << (long long)&z << endl; //简单的强制转换（类型）
    cout<<"int x内存大小"<<sizeof(x)<<endl;
    return 0;
}
