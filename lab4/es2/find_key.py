from scapy.all import *
from scapy.packet import Raw
import statistics
from scapy.layers.bluetooth import *
from scapy.layers.bluetooth4LE import BTLE
import struct
import zlib

def xor(ct1_bytes, ct2_bytes):
    return bytes(c1 ^ c2 for c1, c2 in zip(ct1_bytes, ct2_bytes))

packets = rdpcap('capture-4.pcap')

#initial filtering part that I had done with wireshark
target_addresses = []

for i, p in enumerate(packets):

    if p.haslayer(BTLE) and p.haslayer(ATT_Write_Request):
        if p[ATT_Write_Request].gatt_handle == 0x0043:
            addr = p[BTLE].access_addr

            if addr not in target_addresses:
                target_addresses.append(addr)

#dictionary to save only connessions with target access adrresses
connections = {}

for p in packets:
    if p.haslayer(BTLE) and p.haslayer(ATT_Hdr):
        addr = p[BTLE].access_addr

        if addr not in target_addresses:
            continue

        if addr not in connections:
            connections[addr] = {}

        #Rcvd Read Response
        if p.haslayer(ATT_Read_Response):
            connections[addr]["counter"] = p[ATT_Read_Response].value

        #Rcvd Handle Value Notification
        elif p.haslayer(ATT_Handle_Value_Notification):
            handle = p[ATT_Handle_Value_Notification].gatt_handle
            val = p[ATT_Handle_Value_Notification].value

            #the first one is the challenge, it always have code 0x0040
            if handle == 0x0040:
                connections[addr]["challenge"] = val
            #the second one is the status
            elif handle == 0x0045:
                connections[addr]["status"] = val

        #Sent Write Request
        elif p.haslayer(ATT_Write_Request):
            if p[ATT_Write_Request].gatt_handle == 0x0043:
                connections[addr]["command"] = p[ATT_Write_Request].data

#the first connection alone is enough to calculate the key
first_conn = connections[target_addresses[0]]
print(type(first_conn["command"]), first_conn["command"], 'length: ', len(first_conn["command"])) #it's not an hex as in wireshark, it is already in bytes

key_closed = first_conn["status"][0] #the success has 0x00 as status value, so 0x00 xor first_status_byte remains equal to first_status_byte

#the opcode need to open the lock is first_command_byte xor key0
op_closed = bytes([first_conn['command'][0] ^ key_closed])  #0x02


#counter and challenge are the same in command and status, the cyphertext is the same
key_counter = xor(first_conn["command"][1:3], first_conn["counter"]) #2 bytes
key_challenge = xor(first_conn["command"][3:7], first_conn["challenge"]) #4 bytes

#to calculate the part of the key used to do the xor of the crc it is necessary to recalculate the crc
plain_bytes = op_closed + first_conn['counter'] + first_conn['challenge'] #the crc is based on the first 7 bytes
crc32 = struct.pack("<I", zlib.crc32(plain_bytes) & 0xFFFFFFFF)

key_crc = xor(first_conn["command"][7:], crc32)

complete_key = bytes([key_closed]) + key_counter + key_challenge + key_crc
print('complete key', complete_key, type(complete_key))


max_counter = 0

for addr in target_addresses:
    decrypted_bytes = xor(connections[addr]["command"], complete_key)
    counter = int.from_bytes(decrypted_bytes[1:3])

    max_counter = max(max_counter, counter)

print('max counter found in connections: ', max_counter)