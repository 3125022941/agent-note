#include <iostream>
using namespace std;
#include <set>
void test01(){
    set<int>s;
    //set<int>类内部定义的迭代器
    pair<set<int>::iterator,bool>ret=s.insert(10);
    if(ret.second){
        cout<<"插入成功"<<endl;
    }else{
        cout<<"插入失败"<<endl;
    }
    ret=s.insert(10);
    if(ret.second){
        cout<<"第二次插入成功"<<endl;
    }else{
        cout<<"第二次插入失败"<<endl;
    }
    multiset<int>ms;
    //允许插入重复的值
    ms.insert(10);
    ms.insert(10);
    ms.insert(10);
    for(multiset<int>::iterator it=ms.begin();it!=ms.end();it++){
        cout<<*it<<" ";
    }
    cout<<endl;
}
int main(){
    test01();
    return 0;
}