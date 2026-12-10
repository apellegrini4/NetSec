from scapy.all import *
from scapy.packet import Raw
import statistics
from scapy.layers.bluetooth import *
from scapy.layers.bluetooth4LE import BTLE

packets = rdpcap('capture-4.pcap')
# print(len(packets))

#BTLE_RF, BTLE, BTLE_DATA, L2CAP_Hdr and ATT_Hdr

packet_list = []

for i, p in enumerate(packets):
    # print(p.show())   
    # print(type(p))

    if p.haslayer(BTLE) and p.haslayer(ATT_Handle_Value_Notification) and p.haslayer(ATT_Hdr):

        if hex(p[BTLE].access_addr) == '0xab9a27f0' and hex(p[ATT_Hdr].opcode) == '0x1b' and p[ATT_Handle_Value_Notification].gatt_handle == 0x000f:
            packet_list.append(p)

#al posto dell'uuid dato che non esiste un modo per leggere dentro ad handle e quindi l'uuid uso il valore dell'handle che è comunque univoco

dictionary = {}

for p in packet_list:
    value = bytes(p.value)
    seq = int.from_bytes(value[:2], 'little')

    dictionary[seq] = value[2:]


data = b''.join(dictionary[i] for i in sorted(dictionary))
print(data.decode())
