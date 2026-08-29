#include <iostream>
#include <vector>
#include<string>
using namespace std;
int main(){
    //vector 基础使用
    //vector<类型> 变量名（数组初始数量）
    vector<int>vi;
    vector<string>vs;
    vector<double>vd{1.1,1.2,1.3};
    vector<bool>vb(10);

    cout<<"vs.size()="<<vs.size()<<endl;
    cout<<"vd.size()="<<vd.size()<<endl;
    cout<<"vb.size()="<<vb.size()<<endl;

}