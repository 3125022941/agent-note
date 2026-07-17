# 08前端三件套 HTML/CSS/JavaScript

不管前端框架怎么变、工具链怎么更新，浏览器只认识三样东西：HTML、CSS、JavaScript

# HTML：页面的骨架

```Plain Text
<h1>这是标题</h1>
<p>这是一段文字</p>
<button>点击我</button>
```

`\&lt;h1\&gt;` 是开始标签，`\&lt;/h1\&gt;` 是结束标签，中间夹的是内容。浏览器看到 `\&lt;h1\&gt;` 就知道这是个一级标题，会把文字渲染得又大又粗。

大多数标签成对出现（开始标签 \+ 结束标签），少数标签（如 `\&lt;br\&gt;` 换行、`\&lt;img\&gt;` 图片、`\&lt;input\&gt;` 输入框）不需要结束标签，因为它们不包裹内容

标签可以嵌套，形成层级关系：

```XML
<div>
    <h2>用户信息</h2>
    <p>姓名：张三</p>
    <p>职业：工程师</p>
</div>
```

## 标签的属性

标签上可以加属性来提供额外信息。比如 `\&lt;a href=\&\#34;\.\.\.\&\#34;\&gt;` 里的 `href` 指定链接地址，`\&lt;img src=\&\#34;\.\.\.\&\#34;\&gt;` 里的 `src` 指定图片路径。



有两个属性特别重要，后面会频繁用到：

`id` 给元素起一个唯一的名字，方便 JavaScript 精确定位它。一个页面里同一个 id 只能出现一次。

`class` 给元素分类，方便 CSS 批量设置样式。多个元素可以有相同的 class。

```XML

<div id="user-profile">...</div>


<p class="highlight">这段文字需要高亮</p>
<p class="highlight">这段也需要高亮</p>
```

类比一下：`id` 像身份证号，全局唯一；`class` 像职业标签，多个人可以是同一职业。

## DOM树

浏览器解析 HTML 后，会在内部构建一棵树形结构，叫做 DOM 树（Document Object Model，文档对象模型）。每个标签对应树上的一个元素节点，标签里的文字会成为文本节点，嵌套关系就是父子关系。

```XML
<html>
<head></head>
<body>
    <h1>一级标题</h1>
    <div>
        <p>姓名：张三</p>
        <p>职业：工程师</p>
    </div>
    <button>点击</button>
</body>
</html>
```

```Plain Text
html
├── head
└── body
    ├── h1 ("一级标题")
    ├── div
    │   ├── p ("姓名：张三")
    │   └── p ("职业：工程师")
    └── button ("点击")
```

# CSS:页面的皮肤

CSS 的基本语法是「选择器 \+ 样式声明」：

```Plain Text
选择器 {
    属性: 值;
    属性: 值;
}
```

选择器决定「改谁的样式」，花括号里的声明决定「改成什么样」。CSS 有三种最常用的选择器：

```Python
/* 标签选择器：所有 <p> 标签 */
p {
    color: gray;
}

/* class 选择器：所有 class="highlight" 的元素（注意前面有个点） */
.highlight {
    background-color: yellow;
}

/* id 选择器：id="title" 的那个元素（注意前面有个井号） */
#title {
    font-size: 32px;
}
```

# JavaScript：页面的灵魂

JavaScript 的基础语法（变量、函数、条件判断等）可以参考 [JavaScript 基础入门](https://labuladong.online/zh/programming-language/js/setup/) 系列教程，这里不重复讲。我们重点看 JS 在浏览器里特有的能力：操作 DOM 和响应用户事件。



JS 代码写在 HTML 的 `\&lt;script\&gt;` 标签里，浏览器遇到它就知道要执行代码了。前面说过，浏览器把 HTML 解析成一棵 DOM 树，JavaScript 在浏览器里做的事情，本质上就是在这棵树上增删改查：通过 `document\.getElementById` 找到某个元素，修改它的文本、样式、属性；通过监听 `click`、`input` 等事件，响应用户的操作。



# 三剑客合体

先看 HTML 部分。`\&lt;button onclick=\&\#34;increment\(\)\&\#34;\&gt;增加\&lt;/button\&gt;` 创建了一个按钮，`onclick` 属性告诉浏览器「点击时调用 JavaScript 的 `increment\(\)` 函数」。`\&lt;div id=\&\#34;count\&\#34;\&gt;0\&lt;/div\&gt;` 创建了一个显示数字的区域，`id=\&\#34;count\&\#34;` 给它起了个名字，方便 JS 定位。



再看 CSS。`button \{ background\-color: \#4CAF50; color: white; \}` 让所有按钮变成绿底白字，`button:hover` 定义了鼠标悬停时背景色变深，`\.counter \{ font\-size: 48px; \}` 让数字显示得很大。



然后是 JavaScript。当用户点击「增加」按钮时，`increment\(\)` 函数被调用：先执行 `count\+\+` 让变量加 1，然后调用 `updateDisplay\(\)`，通过 `document\.getElementById\(\&\#39;count\&\#39;\)` 找到那个显示数字的 `\&lt;div\&gt;`，把它的文本内容更新为新的数值。

```HTML
<!DOCTYPE html>
<html>
<head>
    <style>
        /* CSS：定义样式 */
        .container {
            text-align: center;
            margin-top: 40px;
            font-family: sans-serif;
        }
        .counter {
            font-size: 48px;
            color: #333;
            margin: 20px 0;
        }
        button {
            font-size: 16px;
            padding: 10px 20px;
            margin: 5px;
            cursor: pointer;
            background-color: #2196F3;
            color: white;
            border: none;
            border-radius: 4px;
        }
        button:hover {
            background-color: #45a049;    //改这里换按钮颜色
        }
    </style>
</head>
<body>
    <!-- HTML：定义结构 -->
    <div class="container">
        <h1>简单计数器</h1>
        <div class="counter" id="count">0</div>
        <button onclick="increment()">增加</button>
        <button onclick="decrement()">减少</button>
        <button onclick="reset()">重置</button>
    </div>

    <script>
        // JavaScript：定义行为
        let count = 0;

        function increment() {
            count++;
           // count++;
            updateDisplay();
        }

        function decrement() {
            count--;
            //count--;
            updateDisplay();
        }

        function reset() {
            count = 0;
            updateDisplay();
        }

        function updateDisplay() {
            document.getElementById('count').textContent = count;
        }
    </script>
</body>
</html>
```

# 文件分离

```YAML
.container {
    text-align: center;
    margin-top: 40px;
    font-family: sans-serif;
}

.counter {
    font-size: 48px;
    color: #333;
    margin: 20px 0;
}

button {
    font-size: 16px;
    padding: 10px 20px;
    margin: 5px;
    cursor: pointer;
    background-color: #4CAF50;
    color: white;
    border: none;
    border-radius: 4px;
}

button:hover {
    background-color: #45a049;
}
```

```HTML
<!DOCTYPE html>
<html>
<head>
    <!-- 引入外部 CSS 文件 -->
    <link rel="stylesheet" href="styles.css">
</head>
<body>
    <div class="container">
        <h1>简单计数器</h1>
        <div class="counter" id="count">0</div>
        <button onclick="increment()">增加</button>
        <button onclick="decrement()">减少</button>
        <button onclick="reset()">重置</button>
    </div>
    <!-- 引入外部 JavaScript 文件 -->
    <script src="app.js"></script>
</body>
</html>
```

```YAML
.container {
    text-align: center;
    margin-top: 40px;
    font-family: sans-serif;
}

.counter {
    font-size: 48px;
    color: #333;
    margin: 20px 0;
}

button {
    font-size: 16px;
    padding: 10px 20px;
    margin: 5px;
    cursor: pointer;
    background-color: #4CAF50;
    color: white;
    border: none;
    border-radius: 4px;
}

button:hover {
    background-color: #45a049;
}
```



