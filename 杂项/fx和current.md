先记一句：

```cpp
current_ = 最新灯效
fx       = EffectLoop正在执行的灯效
```

---

### fx 是什么

在 `EffectLoop()` 开头：

```cpp
rgb::Effect fx;
```

定义了一个局部变量。

类型是：

```cpp
rgb::Effect
```

例如：

```cpp
fx = Breath(White)
```

或者：

```cpp
fx = Solid(Red)
```

后面真正执行灯效时：

```cpp
switch (fx.type)
```

看的就是它。

所以：

```text
fx = 当前线程正在跑的灯效
```

---

### current_ 从哪里来

在类里面：

```cpp
rgb::Effect current_{};
```

这是成员变量。

它会被外部 API 修改：

```cpp
void RgbLedManager::Apply(const rgb::Effect& fx) {
    current_ = fx;
    ++version_;
}
```

例如业务代码：

```cpp
rgb.Apply(rgb::Effect::Breath(rgb::colors::kWhite));
```

执行后：

```text
current_ = 白色呼吸
version_++
```

---

### 然后怎么到 fx

EffectLoop 发现：

```cpp
version_ != seen
```

说明有人调用了：

```cpp
Apply(...)
```

于是：

```cpp
fx = current_;
seen = version_;
```

变成：

```text
current_ = 白色呼吸
fx       = 白色呼吸
```

然后下面：

```cpp
switch (fx.type)
```

开始真正执行白色呼吸。

---

所以整个流程是：

```text
业务层
    ↓
Apply(Breath White)
    ↓
current_ = Breath White
    ↓
version_++
    ↓
EffectLoop发现 version_变了
    ↓
fx = current_
    ↓
switch(fx.type)
    ↓
开始执行呼吸灯
```

一句话记忆：

```text
current_ = 最新命令

fx = worker线程当前正在执行的命令
```
