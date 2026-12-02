package com.academic.assistant;
import org.springframework.boot.SpringApplication; import org.springframework.boot.autoconfigure.SpringBootApplication; import org.springframework.scheduling.annotation.EnableAsync;
@SpringBootApplication @EnableAsync public class ResearchAssistantApplication { public static void main(String[] args){SpringApplication.run(ResearchAssistantApplication.class,args);} }
