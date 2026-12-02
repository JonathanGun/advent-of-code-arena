//build:-static -nostdlib -N
mov w2,0x7052
movk w2,0x199,lsl 16
adr x1,b
mov x8,63
svc 0
ldr x4,[x1]
and x4,x4,x4,lsl 1
tst x4,0x0808080808080808
csetm w4,ne
b.ne 2f
1:ldrb w3,[x1],1
ror w5,w2,w3
cmp w5,w4
csel w4,w5,w4,hi
cbnz w3,1b
2:mov w3,6
mul w0,w0,w3
add w0,w0,2
sub w0,w0,w4,lsr 29
mov w6,10
mov x1,sp
3:add w5,w0,48
udiv w0,w0,w6
msub w5,w0,w6,w5
strb w5,[x1,-1]!
cbnz w0,3b
mov x0,1
sub x2,sp,x1
mov x8,64
svc 0
mov x0,0
mov x8,93
svc 0
.comm b,4097
