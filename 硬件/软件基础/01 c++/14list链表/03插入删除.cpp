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
    list<int>L;
    //尾插
    L.push_back(10);
    L.push_back(20);
    L.push_back(30);
    //头插
    L.push_front(100);
    L.push_front(200);
    L.push_front(300);
    printList(L);
    //尾删
    L.pop_back();
    printList(L);
    //头删
    L.pop_front();
    printList(L);
    //insert插入
    list<int>::iterator it=L.begin();
    it++;
    L.insert(it,1000);
    printList(L);
    //删除
    it=L.begin();
    L.erase(it);
    cout<<"删除后";
    printList(L);
    //移除
    L.push_back(1000);
    printList(L);
    L.remove(1000);
    printList(L);

}
int main(){
    test01();
    return 0;
}