#include <iostream>
#include <vector>
#include<string>
#include <algorithm>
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

    //增加内容，内存不够时会扩充
    vi.push_back(10);
    vi.push_back(11);
    vi.push_back(12);
    
    //修改
    vi[0]=100;
    vi[1]=200;

    //遍历访问
    //1. for循环
    for(int i=0;i<vi.size();i++)
        cout<<vi[i]<<" ";
    cout<<endl;
    //2.c++11 for
    for(auto c:vi)
        cout<<c<<" ";
    cout<<endl;
    //3.迭代器访问
    vector <int>::iterator itr=vi.begin();
    for (auto itr=vi.begin();itr!=vi.end();itr++)
        cout<<*itr<<" ";
    cout<<endl;

    // 查找
    //find规则：查找第一个符合条件的元素，返回迭代器
    //如果未找到，返回vi.end()
    //
    auto f= find(vi.begin(),vi.end(),200);
    if(f!=vi.end()){ //判断有没有找到，如果有找到
        cout<<"f="<<*f<<" "<<endl; //*f 解引用取出那个元素的值（这里是 200 ），输出： f=200 。
        cout<<"1"<<endl;
    }
    vi.erase(f);

    vi.push_back(1);
    vi.push_back(2);
    vi.push_back(3);
    for(auto c:vi)
        cout<<c<<" ";
    cout<<endl;
    
    //插入
    vi.insert(vi.begin(),101);
    vi.insert(vi.end(),102);
    for(auto c:vi)
        cout<<c<<" ";
    cout<<endl;

    //查找+插入
    auto f1=find(vi.begin(),vi.end(),1);
    if(f1!=vi.end())
        vi.insert(f1,201);
    for(auto c:vi)
        cout<<c<<" ";
    cout<<endl;
}