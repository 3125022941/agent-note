#include <iostream>
using namespace std;
#include <set>
void test01(){
    set<int>s1;
    s1.insert(50);
    s1.insert(30);
    s1.insert(40);
    s1.insert(10);
    set<int>::iterator pos=s1.find(30);//查找返回迭代器
    if(pos!=s1.end()){
        cout<<"找到元素:"<<*pos<<endl;
    }else{
        cout<<"未找到元素"<<endl;
    }
}
//
void test02(){
    set<int>s1;
    s1.insert(50);
    s1.insert(30);
    s1.insert(40);
    s1.insert(10);
    
    //统计30的个数
    int num=s1.count(30);
    cout<<"30的个数为："<<num<<endl;
}
int main(){
    test01();
    test02();
    return 0;
}