import requests,re
L=lambda d:chr(ord('Q')+int(d))
TM=list('ZWROQQSRQPRRQTQUQUSSWRQQW')
M={1:21,2:18,3:17,4:14,5:13,6:10,7:8,8:7,10:2,11:1,12:22,15:5,0:23,9:4,13:16,14:12}
def code(p):
    c=TM[:]
    for i,pos in M.items(): c[pos]=L(p[i])
    return ''.join(c)
