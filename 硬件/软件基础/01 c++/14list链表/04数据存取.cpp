#include <iostream>
using namespace std;
#include <list>
void printList(const list<int>&L){
    for(list<int>::const_iterator it=L.begin();it!=L.end();it++){
        cout<<*it<<" ";
    }
    cout<<endl;
}
void test01(){
    list<int>L1;
    L1.push_back(10);
    L1.push_back(20);
    L1.push_back(30);
    printList(L1);
    //L1[0]不可以用[]访问list容器中的元素
    //L1.at(0) 不可以用at方式访问list容器中的元素
    //list本质链表 不是用连续线性空间存储数据,迭代器不支持随机访问
    cout<<"第一个元素为："<<L1.front()<<endl;
    cout<<"最后一个元素为："<<L1.back()<<endl;
    //验证迭代器不支持随机访问
    list<int>::iterator it=L1.begin();
    it++; //it=it+1报错,不支持随机访问
    cout<<"it+1为："<<*it<<endl;

}
int main(){
    test01();
    return 0;
}