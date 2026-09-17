# 1.成员变量和成员函数是分开存储的
```cpp
class Person{
	int m_A;//非静态成员变量 属于类的对象上
	static int m_B;//静态成员变量 不属于类的对象上
	void func(){ //非静态成员函数  不属于类的对象上
		
	}
	static void func2(){} //静态成员函数 不属于类的对象上
};
int Person::m_B=0;
void test01(){
	Person p;
	//空对象占用内存空间为：1
	//为了区分空对象占内存的位置
	//每个空对象也应该有一个独一无二的内存地址
	cout<<"size of p="<<sizeof(p)<<endl;
}
void test02(){
	Person p;
	cout<<"size of p="<<sizeof(p)<<endl;//非空对象字节4
}
```

# 2.this指针
```cpp
//2.返回对象本身用*this
class Person{
public:
	Person(int age)
	{
		this->age=age;//指向被调用的成员函数所属对象
	}
	int age;
};
//1.解决名称冲突
void test01(){
	Person p1(18);
	cout<<"p1的年龄为："<<p1.age<<endl;
}
```