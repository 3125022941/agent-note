# 类与面向对象

## 类的定义

用 `class` 关键字定义一个类。类就是一个模板，定义了这类对象有什么属性（数据）和什么方法（操作）。

```Python
class Student:
    # __init__ 是构造方法，创建对象时自动调用
    # self 指向当前对象本身，类似其他语言的 this
    def __init__(self, name, age):
        # 给对象绑定属性
        self.name = name
        self.age = age
        self.scores = []

    # 定义方法：添加成绩
    def add_score(self, score):
        self.scores.append(score)

    # 定义方法：计算平均分
    def average(self):
        if not self.scores:
            return 0
        return sum(self.scores) / len(self.scores)

# 创建对象（实例化）
alice = Student("Alice", 20)
bob = Student("Bob", 21)

# 调用方法
alice.add_score(90)
alice.add_score(85)
alice.add_score(92)

bob.add_score(78)
bob.add_score(88)

# 访问属性和调用方法
# 输出：Alice 的平均分：89.0
print(f"{alice.name} 的平均分：{alice.average()}")
# 输出：Bob 的平均分：83.0
print(f"{bob.name} 的平均分：{bob.average()}")
```

## 属性的访问和修改

Python 的对象属性是完全开放的，可以随时读取和修改，也可以动态添加新属性

```Python
class Dog:
    def __init__(self, name, breed):
        self.name = name
        self.breed = breed

dog = Dog("旺财", "柴犬")

# 读取属性
# 输出：旺财 是一只 柴犬
print(f"{dog.name} 是一只 {dog.breed}")

# 修改属性
dog.name = "大黄"
# 输出：大黄
print(dog.name)

# Python 甚至允许动态添加属性
dog.age = 3
# 输出：大黄 今年 3 岁
print(f"{dog.name} 今年 {dog.age} 岁")
```

## 继承

继承就是「在已有类的基础上扩展」。子类自动拥有父类的所有属性和方法，还可以添加新的或者重写已有的。

```Python
# 父类
class Animal:
    def __init__(self, name):
        self.name = name

    def speak(self):
        return "..."

# 子类：括号里写父类名
class Cat(Animal):
    def speak(self):
        return "喵~"

class Dog(Animal):
    def speak(self):
        return "汪！"

# 子类自动拥有父类的 __init__，所以可以传 name
cat = Cat("小花")
dog = Dog("旺财")

# 输出：小花 说：喵~
print(f"{cat.name} 说：{cat.speak()}")
# 输出：旺财 说：汪！
print(f"{dog.name} 说：{dog.speak()}")
```

```Python
class Animal:
    def __init__(self, name):
        self.name = name

    def info(self):
        return f"名字：{self.name}"

class Pet(Animal):
    def __init__(self, name, owner):
        # 先调用父类的 __init__，设置 name
        super().__init__(name)
        # 再设置子类特有的属性
        self.owner = owner

    # 重写 info 方法，在父类基础上扩展
    def info(self):
        # 调用父类的 info 方法
        base_info = super().info()
        return f"{base_info}，主人：{self.owner}"

pet = Pet("小白", "张三")
# 输出：名字：小白，主人：张三
print(pet.info())
```

`super()` 返回一个代理对象，通过它可以调用父类的方法。`super().init(name)` 就是调用父类 Animal 的 `init`，确保 `name` 属性被正确设置，然后子类再添加自己的 `owner` 属性。

## 魔术方法

### __str__和

# 装饰器与with语句

## 闭包

这就是闭包：内部函数引用了外部函数的变量，即使外部函数已经执行完毕，这些变量依然被保留着。内部函数「记住」了它被创建时的环境。

```Python
def make_greeter(greeting):
    # 在函数内部定义另一个函数
    def greeter(name):
        # 内部函数使用了外部函数的变量 greeting
        print(f"{greeting}, {name}!")
    # 把内部函数作为返回值返回
    return greeter

# make_greeter 返回的是一个函数
hello = make_greeter("你好")
hi = make_greeter("Hi")

# 调用返回的函数
# 输出：你好, Alice!
hello("Alice")
# 输出：Hi, Bob!
hi("Bob")
# 输出：你好, Charlie!
hello("Charlie")
```

```Python
def make_counter(start=0):
    # count 是外部函数的变量
    count = [start]

    def counter():
        # 用列表而不是普通变量，原因见下文解释
        current = count[0]
        count[0] += 1
        return current

    return counter

# 创建两个独立的计数器
counter_a = make_counter(0)
counter_b = make_counter(100)

# 各自独立计数
# 输出：A: 0, 1, 2
print(f"A: {counter_a()}, {counter_a()}, {counter_a()}")
# 输出：B: 100, 101, 102
print(f"B: {counter_b()}, {counter_b()}, {counter_b()}")
```

## 装饰器

理解了闭包之后，装饰器就好讲了。

假设你有一堆函数，想在每个函数执行前后打印日志。最笨的办法是在每个函数里手动加 `print`，但这样太啰嗦了。装饰器的思路是：写一个「包装函数」，把原函数包一层，在调用前后加上额外的逻辑。

```Python
import time

def timer(func):
    """一个计时装饰器，测量函数的执行时间"""
    # wrapper 用 *args, **kwargs 接收所有参数
    # 再原样传给原函数，这样不管原函数有几个参数都能通用
    def wrapper(*args, **kwargs):
        start = time.time()
        # 调用原函数
        result = func(*args, **kwargs)
        end = time.time()
        # 每个函数都有 __name__ 属性，记录了函数的名字
        print(f"{func.__name__} 执行耗时：{end - start:.4f} 秒")
        return result
    return wrapper

# 手动使用装饰器：用 timer 包装 slow_add
def slow_add(a, b):
    # time.sleep(0.1) 暂停 0.1 秒，模拟耗时操作
    time.sleep(0.1)
    return a + b

# 把 slow_add 传给 timer，得到包装后的版本
slow_add = timer(slow_add)

# 调用的是 wrapper，它会先计时，再调用原函数，再打印耗时
result = slow_add(1, 2)
# 输出类似：slow_add 执行耗时：0.10xx 秒
# 输出：结果：3
print(f"结果：{result}")
```