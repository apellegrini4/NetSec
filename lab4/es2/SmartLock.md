# Smart Lock

## Wireshark analysis

First I filtered by btatt.value to get only packets containing data.
Then I added the filter on the **method** to find packets of type Write Request, since I know the app writes frames of 11 bytes.

The combined filter is then: `btatt.value and btatt.opcode.method == "Write Request"` 

I have 14 packets left, the handle code always turns out to be either *0x0041* or *0x0043*, while the access addresses are all different.
“Write request” packets that have a 22-character long hexadecimal string as their value (i.e., an 11-byte frame once decoded) all have a handle value of ***0x0043***. Therefore, I filter the packets again by adding this constraint.

The complete filter is: `btatt.handle == 0x0043 and btatt.opcode.method == "Write Request"` 

Starting from this list I take the *access address* of one packet at a time so that I can then filter by that and identify all connections.
Leaving the default order and taking only the first packet as a reference I get only 10 packets, which are those belonging to the first connection.

Filter used: `btle.access_address == 0x99f3a97c and btatt`

![First connection](./img_first_conn.png)

#### In the photo there are in order:

- the counter which is the value of the Rcvd Read Response packet
- the challenge which is the value of the Rcvd Handle Value Notification packet
- the command which is the value of the Sent Write Request packet
- the ciphered status which is the value of the Rcvd Handle Value Notification packet

## Script Logic

In the ‘find_key.py’ file, I replicate the analysis performed in Wireshark by saving the list of access addresses I'm interested in inside a list: those with a handle value of 0x0043.
After that, for each of the target connections (whose access address belongs to the list) I save all the useful data I have available: counter, challenge, status and command. Thanks to them I can get the cipher key.

The ‘encryption’ used for the frames is a simple ***xor***, which can be deduced from the fact that comparing the 11 command and status bytes of the first connection the 6 central bytes (counter and challenge) are identical. In addition, the typical notation was present in the slide specifications.

Knowing the value of op code in case of success and the plaintext values of challenge and counter it’s possible to derive much of the key. The remaining piece concerns crc32, which can be calculated with the plaintext bytes using the zlib.crc32() function. 

XORing each piece with the corresponding cipher piece yields the entire key.

The ‘server.py’ file implements a simple TCP server in Python to be able to communicate with the lock and open it using the previously found key to correctly encrypt the response frame.