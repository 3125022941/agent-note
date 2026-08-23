---
type: 算法题笔记
tags:
  - 算法
  - 字符串
  - KMP
  - 前缀表
status: 已整理
date_creation: 2026-07-21
date_updated: 2026-07-22
source: leetcode-master/problems/0028.实现strStr.md
platform: 力扣
problem_id: "28"
problem_name: 实现 strStr()
---

# 28.实现 strStr()

[力扣题目链接](https://leetcode.cn/problems/find-the-index-of-the-first-occurrence-in-a-string/)

# 一句话总结

> 在一个字符串 `haystack` 中，查找另一个字符串 `needle` 第一次出现的位置；如果找不到，就返回 `-1`。

# 题目描述

给定两个字符串：

- `haystack`：文本串，也就是被查找的字符串；
- `needle`：模式串，也就是要找的字符串。

要求：

> 在 `haystack` 中找出 `needle` 第一次出现的下标。如果不存在，则返回 `-1`。

## 示例 1

```text
输入：haystack = "hello", needle = "ll"
输出：2
```

解释：

```text
h e l l o
0 1 2 3 4
    l l
```

`"ll"` 从下标 `2` 开始出现，所以返回 `2`。

## 示例 2

```text
输入：haystack = "aaaaa", needle = "bba"
输出：-1
```

解释：

`"bba"` 没有在 `"aaaaa"` 中出现，所以返回 `-1`。

## 特殊情况

如果 `needle` 是空字符串，返回：

```text
0
```

这和 C 语言的 `strstr()`、Java 的 `indexOf()` 定义一致。

# 思路分析

这道题是 KMP 的经典题。

KMP 主要用来解决：

> 在一个字符串中，高效查找另一个字符串是否出现过。

## 暴力匹配怎么做？

最直接的方法是：从 `haystack` 的每个位置开始，尝试和 `needle` 一个字符一个字符比较。

比如：

```python
haystack = "hello"
needle = "ll"
```

从下标 `0` 开始：

```text
he != ll
```

从下标 `1` 开始：

```text
el != ll
```

从下标 `2` 开始：

```text
ll == ll
```

所以返回 `2`。

暴力法容易理解，但缺点是：

> 一旦中间匹配失败，模式串会从头再来，可能重复比较很多字符。

## KMP 为什么更快？

KMP 的核心思想是：

> 当字符串不匹配时，利用之前已经匹配过的信息，让模式串跳到合适的位置，而不是从头开始。

这个“之前已经匹配过的信息”，就是由 **前缀表 / next 数组** 保存的。

# 核心概念

## 文本串和模式串

在本题中：

| 名称 | 变量 | 含义 |
|---|---|---|
| 文本串 | `haystack` | 被查找的字符串 |
| 模式串 | `needle` | 要查找的字符串 |

例如：

```python
haystack = "aabaabaafa"
needle = "aabaaf"
```

意思是：

> 在文本串 `aabaabaafa` 中查找模式串 `aabaaf`。

## 前缀和后缀

对于字符串：

```text
aabaa
```

它的前缀是不包含最后一个字符、从开头开始的子串：

```text
a
aa
aab
aaba
```

它的后缀是不包含第一个字符、到结尾结束的子串：

```text
a
aa
baa
abaa
```

其中最长相等前后缀是：

```text
aa
```

长度是 `2`。

## next 数组是什么？

`next` 数组记录：

> 模式串每个位置之前，包括当前位置，最长相等前后缀的长度。

以：

```python
needle = "aabaaf"
```

为例：

| 子串 | 最长相等前后缀 | 长度 |
|---|---|---|
| `a` | 无 | 0 |
| `aa` | `a` | 1 |
| `aab` | 无 | 0 |
| `aaba` | `a` | 1 |
| `aabaa` | `aa` | 2 |
| `aabaaf` | 无 | 0 |

所以前缀表，也就是不减一版本的 `next` 数组是：

```python
[0, 1, 0, 1, 2, 0]
```

# 关键步骤

本笔记使用更适合初学者理解的 **前缀表不减一版本**。

KMP 分成两步：

1. 根据 `needle` 构造 `next` 数组；
2. 使用 `next` 数组在 `haystack` 中匹配 `needle`。

# python代码

```python
class Solution:
    def strStr(self, haystack: str, needle: str) -> int:
        if len(needle) == 0:
            return 0

        next = [0] * len(needle)
        self.getNext(next, needle)

        j = 0
        for i in range(len(haystack)):
            while j > 0 and haystack[i] != needle[j]:
                j = next[j - 1]

            if haystack[i] == needle[j]:
                j += 1

            if j == len(needle):
                return i - len(needle) + 1

        return -1

    def getNext(self, next, s):
        j = 0
        next[0] = 0

        for i in range(1, len(s)):
            while j > 0 and s[i] != s[j]:
                j = next[j - 1]

            if s[i] == s[j]:
                j += 1

            next[i] = j
```

# 逐行详解

## 主函数：`strStr`

```python
class Solution:
```

力扣要求把代码写在 `Solution` 类中。

---

```python
    def strStr(self, haystack: str, needle: str) -> int:
```

定义函数 `strStr`。

参数：

- `haystack`：文本串；
- `needle`：模式串。

返回值：

- 如果找到了，返回第一次出现的位置；
- 如果没找到，返回 `-1`。

---

```python
        if len(needle) == 0:
            return 0
```

如果 `needle` 是空字符串，按题目要求直接返回 `0`。

---

```python
        next = [0] * len(needle)
```

创建一个长度和 `needle` 一样的数组，用来保存前缀表。

例如：

```python
needle = "aabaaf"
```

初始时：

```python
next = [0, 0, 0, 0, 0, 0]
```

---

```python
        self.getNext(next, needle)
```

调用 `getNext` 函数，计算 `needle` 的前缀表。

如果：

```python
needle = "aabaaf"
```

计算后：

```python
next = [0, 1, 0, 1, 2, 0]
```

---

```python
        j = 0
```

`j` 指向 `needle` 当前正在匹配的位置。

可以简单理解为：

> `j` 表示 `needle` 已经匹配了多少个字符。

---

```python
        for i in range(len(haystack)):
```

用 `i` 遍历文本串 `haystack`。

也就是说，`i` 指向 `haystack` 当前正在看的字符。

---

```python
            while j > 0 and haystack[i] != needle[j]:
                j = next[j - 1]
```

如果当前字符不匹配，就让 `j` 回退。

注意：不是直接回到 `0`，而是根据 `next[j - 1]` 回退到更合适的位置。

这就是 KMP 的精髓：

> 利用已经匹配过的信息，避免重复比较。

---

```python
            if haystack[i] == needle[j]:
                j += 1
```

如果当前字符匹配成功，说明 `needle` 又多匹配了一个字符，所以 `j += 1`。

---

```python
            if j == len(needle):
                return i - len(needle) + 1
```

如果 `j` 等于 `needle` 的长度，说明整个 `needle` 都匹配成功了。

返回起始下标：

```python
i - len(needle) + 1
```

例如：

```python
haystack = "hello"
needle = "ll"
```

匹配完成时：

```text
i = 3
len(needle) = 2
```

所以起始位置是：

```python
3 - 2 + 1 = 2
```

---

```python
        return -1
```

如果遍历完 `haystack` 都没有找到完整的 `needle`，就返回 `-1`。

# getNext 函数详解

```python
    def getNext(self, next, s):
```

这个函数用来构造字符串 `s` 的前缀表。

在本题中，`s` 就是 `needle`。

---

```python
        j = 0
        next[0] = 0
```

初始化：

- `j = 0`：当前最长相等前后缀长度为 `0`；
- `next[0] = 0`：只有一个字符时，没有相等前后缀。

---

```python
        for i in range(1, len(s)):
```

从下标 `1` 开始遍历模式串。

因为 `next[0]` 已经确定是 `0`。

---

```python
            while j > 0 and s[i] != s[j]:
                j = next[j - 1]
```

如果当前字符 `s[i]` 和前缀位置 `s[j]` 不相等，就回退 `j`。

这里的回退同样依赖前缀表：

```python
j = next[j - 1]
```

---

```python
            if s[i] == s[j]:
                j += 1
```

如果当前字符相等，说明最长相等前后缀长度增加 `1`。

---

```python
            next[i] = j
```

把当前位置的最长相等前后缀长度记录到 `next[i]`。

# 执行过程演示

以：

```python
haystack = "hello"
needle = "ll"
```

为例。

## 第一步：构造 next 数组

`needle = "ll"`

| i | 当前子串 | 最长相等前后缀 | next[i] |
|---|---|---|---|
| 0 | `l` | 无 | 0 |
| 1 | `ll` | `l` | 1 |

所以：

```python
next = [0, 1]
```

## 第二步：匹配 haystack

| i | haystack[i] | j | needle[j] | 结果 |
|---|---|---|---|---|
| 0 | `h` | 0 | `l` | 不匹配，j 仍为 0 |
| 1 | `e` | 0 | `l` | 不匹配，j 仍为 0 |
| 2 | `l` | 0 | `l` | 匹配，j 变成 1 |
| 3 | `l` | 1 | `l` | 匹配，j 变成 2 |

此时：

```python
j == len(needle)
```

说明完整匹配成功。

返回：

```python
i - len(needle) + 1 = 3 - 2 + 1 = 2
```

# 复杂度分析

设：

- `haystack` 长度为 `n`；
- `needle` 长度为 `m`。

## 时间复杂度

```text
O(n + m)
```

原因：

- 构造 `next` 数组需要遍历 `needle`，时间是 `O(m)`；
- 匹配过程需要遍历 `haystack`，时间是 `O(n)`。

所以总时间复杂度是：

```text
O(n + m)
```

## 空间复杂度

```text
O(m)
```

原因：

需要一个长度为 `m` 的 `next` 数组保存前缀表。

# 和暴力法对比

| 方法 | 思路 | 时间复杂度 | 特点 |
|---|---|---|---|
| 暴力法 | 每个位置都重新匹配 | `O(n × m)` | 好理解，但可能重复比较 |
| KMP | 失配时利用 next 数组回退 | `O(n + m)` | 更高效，但理解难度更高 |

# 易错点

## 1. `next[j - 1]` 不要写成 `next[j]`

本笔记使用的是**前缀表不减一版本**。

失配回退时写：

```python
j = next[j - 1]
```

不要写成：

```python
j = next[j]
```

否则容易下标错误或逻辑错误。

## 2. 匹配完成时返回起始位置

匹配完成时，`i` 指向的是匹配片段的最后一个字符。

所以起始位置是：

```python
i - len(needle) + 1
```

不是直接返回 `i`。

## 3. 空字符串要特殊处理

如果 `needle` 为空字符串，需要返回 `0`：

```python
if len(needle) == 0:
    return 0
```

否则后面访问 `needle[j]` 会出错。

# 总结

这题的核心是 KMP。

KMP 最重要的一句话：

> 当匹配失败时，不从头开始，而是利用 `next` 数组跳到合适的位置继续匹配。

`next` 数组保存的是：

> 模式串每个位置之前，包括当前位置，最长相等前后缀的长度。

本题模板需要重点记住两部分：

1. 构造 `next` 数组；
2. 用 `next` 数组进行字符串匹配。

# 练一练

自己尝试推导：

```python
haystack = "aabaabaafa"
needle = "aabaaf"
```

问题：

1. `needle = "aabaaf"` 的 `next` 数组是什么？
2. 最终返回的起始下标是多少？

提示：

```python
next = [0, 1, 0, 1, 2, 0]
```
