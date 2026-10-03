#include <iostream>
using namespace std;
#include<set>
void printSet(const set<int>&s){
    for(set<int>::const_iterator it=s.begin();it!=s.end();it++){
        cout<<*it<<" ";
    }
    cout<<endl;
}
//大小
void test01(){
    set<int>s1;
    s1.insert(10);
    s1.insert(20);
    s1.insert(30);
    s1.insert(40);
    s1.insert(50);
    printSet(s1);
    cout<<"s1的大小为："<<s1.size()<<endl;
    if(s1.empty()){
        cout<<"s1为空"<<endl;
    }
    else{
        cout<<"s1不为空"<<endl;
        cout<<"s1大小为:"<<s1.size()<<endl;
    }
}
//交换
void test02(){
    set<int>s1;
    s1.insert(10);
    s1.insert(20);
    s1.insert(30);
    s1.insert(40);
    s1.insert(50);
    printSet(s1);
    set<int>s2;
    s2.insert(60);
    s2.insert(70);
    s2.insert(80);
    s2.insert(90);
    s2.insert(100);
    printSet(s2);
    //交换
    s1.swap(s2);
    printSet(s1);
    printSet(s2);

}
int main(){
    test01();
    test02();
    return 0;
}