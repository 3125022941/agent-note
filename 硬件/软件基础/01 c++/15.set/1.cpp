#include <iostream>
using namespace std;
#include<set>
void printSet(set<int>&s){
    for(set<int>::const_iterator it=s.begin();it!=s.end();it++){
        cout<<*it<<" ";
    }
    cout<<endl;
}
void test01(){
    set<int>s1;
    //插入数据 只有insert方法
    s1.insert(10);
    s1.insert(20);
    s1.insert(30);
    s1.insert(20);
    s1.insert(40);
    s1.insert(10);
    //遍历容器 
    //set容器特点：所有元素插入时候自动被排序   不会有重复值
    printSet(s1);
    //拷贝构造
    set<int>s2(s1);
    printSet(s2);
    //赋值
    set<int>s3;
    s3=s2;
    printSet(s3);
}
int main(){
    test01();
    return 0;
}