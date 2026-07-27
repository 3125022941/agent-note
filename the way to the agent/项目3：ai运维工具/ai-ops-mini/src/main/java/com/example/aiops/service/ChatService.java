package com.example.aiops.service;

import org.springframework.stereotype.Service;

@Service
public class ChatService {

    public String chat(String message) {
        return "收到：" + message;
    }
}
