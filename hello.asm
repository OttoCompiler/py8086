msg db "Hello from x86 cpu simulator$", 0

start:
    mov dx, msg
    mov ax, 0900h
    int 21h
