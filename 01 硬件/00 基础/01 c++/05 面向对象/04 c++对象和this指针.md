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
class Person{
public:
	Person(int age)
	{
		this->age=age;//指向被调用的成员函数所属对象
	}
	//引用方式返回不会创建新的对象
	 Person &PersonAddAge(Person &p){ 
		this->age+=p.age;
		//this指向p2的指针，而*this指向的就是p2这个对象的本体
		return *this
	}
	int age;
};
//1.解决名称冲突
void test01(){
	Person p1(18);
	cout<<"p1的年龄为："<<p1.age<<endl;
}
//2.返回对象本身用*this
void test02(){
	Person p1(10);
	Person p2(10);
	//链式编程思想
	p2.PersonAddAge(p1).PersonAddAge(p1);
	
	cout<<"p2的年龄为:"<<p2.age<<endl;
	
}
```

# 3.空指针访问成员函数

```cpp
class Person{
public:
	void showClassName(){
		cout<<"this is Person class"<<endl;
	}
	void showPersonAge(){
		//报错的原因是传入的指针为NULL：this->m_Age
		if(this==NULL){
			return;
		}
		cout<<"age ="<<m_Age<<endl;
	}
	int m_Age;
};
void test01(){
	Person *p=NULL;
	p->showClassName();
	p->showPersonAge(); //属性m_Age默认为this->m_Age
```

# 4.const修饰成员函数
```cpp
//常函数
class Person{
public:
	//this指针本质 是指针常量 指针的指向不可修改
	//Person *const this;
	//在成员函数后面加const，修饰this指向，让指针指向的值也不可以修改
	void showPerson()const{
		this->m_B=100;
		//this->m_A=100;
		//this=NULL; //this指针不可以修改指针的指向
		
	}
	void func(){
		m_A=100;
	}
	int m_A;
	mutable int m_B; //特殊变量，即使在常函数中，也可以修改这个值,
}
void test01(){
	Person p;
	p.showPerson();
}
//常对象
void test02(){
	const Person p; //在对象前加const，变为常对象
	p.m_A=100;
	p.m_B=100; //m_B是特殊值，在常对象下也可以修改
	//常对象只能调用常函数
	p.showPerson();
	//p.func(); 常对象不可调用普通成员函数，因为普通成员可以修改属性
	
}
```