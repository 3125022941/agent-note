---
type: Python知识点
title: "[[python语法]]"
tags:
  - Python
  - 语法
  - 面向对象
  - 装饰器
status: 学习中
rating: 3
date_creation: 2026-06-27
---
# Python 语法

> [!summary] 一句话总结
> 这篇用于记录刷算法和写 Python 代码时容易反复用到的语法点。

## 1. 类与面向对象

### 类的定义

类就是一个模板，定义对象有什么属性和方法。

```python
class Student:
    def __init__(self, name, age):
        self.name = name
        self.age = age
        self.scores = []

    def add_score(self, score):
        self.scores.append(score)

    def average(self):
        if not self.scores:
            return 0
        return sum(self.scores) / len(self.scores)


alice = Student("Alice", 20)
bob = Student("Bob", 21)

alice.add_score(90)
alice.add_score(85)
alice.add_score(92)

bob.add_score(78)
bob.add_score(88)

print(f"{alice.name} 的平均分：{alice.average()}")
print(f"{bob.name} 的平均分：{bob.average()}")
```

> [!note] `self` 的理解
> `self` 指向当前对象本身，类似其他语言里的 `this`。

### 属性的访问和修改

Python 的对象属性比较开放，可以读取、修改，也可以动态添加。

```python
class Dog:
    def __init__(self, name, breed):
        self.name = name
        self.breed = breed


dog = Dog("旺财", "柴犬")

print(f"{dog.name} 是一只 {dog.breed}")

dog.name = "大黄"
print(dog.name)

dog.age = 3
print(f"{dog.name} 今年 {dog.age} 岁")
```

## 2. 继承

继承就是在已有类的基础上扩展。子类自动拥有父类的属性和方法，也可以重写父类方法。

```python
class Animal:
    def __init__(self, name):
        self.name = name

    def speak(self):
        return "..."


class Cat(Animal):
    def speak(self):
        return "喵~"


class Dog(Animal):
    def speak(self):
        return "汪！"


cat = Cat("小花")
dog = Dog("旺财")

print(f"{cat.name} 说：{cat.speak()}")
print(f"{dog.name} 说：{dog.speak()}")
```

### `super()`

`super()` 可以调用父类方法，常用于子类扩展父类初始化逻辑。

```python
class Animal:
    def __init__(self, name):
        self.name = name

    def info(self):
        return f"名字：{self.name}"


class Pet(Animal):
    def __init__(self, name, owner):
        super().__init__(name)
        self.owner = owner

    def info(self):
        base_info = super().info()
        return f"{base_info}，主人：{self.owner}"


pet = Pet("小白", "张三")
print(pet.info())
```

> [!warning] 原笔记易错修正
> 应该写 `super().__init__(name)`，不是 `super().init(name)`。

## 3. 魔术方法

魔术方法是 Python 预留的特殊方法，通常以双下划线开头和结尾。

```python
class Book:
    def __init__(self, title, price):
        self.title = title
        self.price = price

    def __str__(self):
        return f"《{self.title}》：{self.price} 元"


book = Book("Python 入门", 59)
print(book)
```

| 魔术方法 | 作用 |
|---|---|
| `__init__` | 创建对象时初始化 |
| `__str__` | 控制 `print(obj)` 的显示 |
| `__len__` | 控制 `len(obj)` 的结果 |
| `__getitem__` | 支持 `obj[index]` |

## 4. 闭包

闭包：内部函数引用了外部函数的变量，即使外部函数执行完毕，这些变量依然被保留。

```python
def make_greeter(greeting):
    def greeter(name):
        print(f"{greeting}, {name}!")

    return greeter


hello = make_greeter("你好")
hi = make_greeter("Hi")

hello("Alice")
hi("Bob")
hello("Charlie")
```

### 计数器例子

```python
def make_counter(start=0):
    count = [start]

    def counter():
        current = count[0]
        count[0] += 1
        return current

    return counter


counter_a = make_counter(0)
counter_b = make_counter(100)

print(f"A: {counter_a()}, {counter_a()}, {counter_a()}")
print(f"B: {counter_b()}, {counter_b()}, {counter_b()}")
```

> [!tip]
> 这里用列表保存 `count`，是为了让内部函数可以修改这个外部状态。后面也可以学习 `nonlocal` 写法。

## 5. 装饰器

装饰器的思路：写一个包装函数，把原函数包一层，在调用前后加额外逻辑。

```python
import time


def timer(func):
    """计时装饰器。"""
    def wrapper(*args, **kwargs):
        start = time.time()
        result = func(*args, **kwargs)
        end = time.time()
        print(f"{func.__name__} 执行耗时：{end - start:.4f} 秒")
        return result

    return wrapper


@timer
def slow_add(a, b):
    time.sleep(0.1)
    return a + b


result = slow_add(1, 2)
print(f"结果：{result}")
```

## 刷算法常用 Python 语法速查

| 场景 | 写法 |
|---|---|
| 类型标注列表 | `from typing import List` |
| 无穷大 | `float("inf")` |
| 计数字典 | `from collections import defaultdict` |
| 普通字典计数 | `d[x] = d.get(x, 0) + 1` |
| 同时拿下标和值 | `for i, x in enumerate(nums):` |
| 倒序遍历下标 | `for i in range(n - 1, -1, -1):` |
| 快速读入 | `import sys; data = sys.stdin.read().split()` |

## 我的复盘

刷算法时不需要先把 Python 语法学完，建议按需补：

1. 遇到题目需要什么语法，就记录在这里；
2. 每个语法点配一个最小例子；
3. 不要只复制代码，要写一句“这个语法解决什么问题”。

## 相关链接

- [[00-算法学习总览]]
- [[数组题型汇总]]