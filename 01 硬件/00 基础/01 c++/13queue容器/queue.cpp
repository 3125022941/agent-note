#include <iostream>
using namespace std;
#include <queue>
//队列  先进先出
class Person{
public:
    Person(string name,int age){
        this->m_Name=name;
        this->m_Age=age;
    }
    string m_Name;
    int m_Age;
};
void test01(){
    queue<Person>q;
    Person p1("ts",30);
    Person p2("swk",300);
    Person p3("zbj",100);
    //入队
    q.push(p1);
    q.push(p2);
    q.push(p3);
    //判断只要队列不为空，查看队头 队尾 出队
    while(!q.empty()){
        //返回队头元素front  队尾back
        cout<<"队头元素:"<<q.front().m_Name<<"年龄:"<<q.front().m_Age<<endl;
        cout<<"队尾元素:"<<q.back().m_Name<<"年龄:"<<q.back().m_Age<<endl;
        //出队
        q.pop();
    }
    //返回队列大小
    cout<<"队列大小为"<<q.size()<<endl;
}
int main(){
    test01();
    return 0;
}