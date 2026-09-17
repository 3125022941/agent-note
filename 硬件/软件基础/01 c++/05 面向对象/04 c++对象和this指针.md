# 1.成员变量和成员函数是分开存储的
```cpp
class Person{
	
};
void test01(){
	Person p;
	//空对象占用内存空间为：1
	//为了区分空对象扎
	cout<<"size of p="<<sizeof(p)<<endl;
}
```