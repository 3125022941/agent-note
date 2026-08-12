package com.example.aiops.controller;

import com.example.aiops.model.ChatRequest;
import com.example.aiops.service.ChatService;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;

@RestController //接口类
@RequestMapping("/api"). //这个类下面所有接口都带api
public class ChatController { 

    private final ChatService chatService;  //真正负责调用ai的对象，controller不负责业务，只负责转发

    //spring启动自动创建chatservice，chatcontroller，吧chatservice放进去
    public ChatController(ChatService chatService) { 
        this.chatService = chatService;
    }

    @PostMapping("/chat")
    public Map<String, String> chat(@RequestBody ChatRequest request) {
        String reply = chatService.chat(request.getMessage()); //request.getMessage()得到“你好”，然后才去到service，从model里面拿的然后给service
        return Map.of("reply", reply);
    }
}
