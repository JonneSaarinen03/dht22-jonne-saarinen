
import dht
import machine
import time
import network
import socket
from umqtt.simple import MQTTClient

# DHT22-anturi GPIO21-pinnissä
sensor = dht.DHT22(machine.Pin(21))

# Pico W:n sisäinen LED
led = machine.Pin("LED", machine.Pin.OUT)
led.off()

# Wi-Fi-yhteys
SSID = "Omahotspot"
PASSWORD = "Jonnes12"

wlan = network.WLAN(network.STA_IF)
wlan.active(True)
wlan.connect(SSID, PASSWORD)

print("Yhdistetään verkkoon...")

while not wlan.isconnected():
    time.sleep(1)

ip = wlan.ifconfig()[0]
print("IP-osoite:", ip)

# MQTT-yhteys
client = MQTTClient(
    b"picow",
    b"iot.research.hamk.fi",
    keepalive=60
)

client.connect()
print("MQTT-yhteys muodostettu!")

# HTTP-palvelimen käynnistys
addr = socket.getaddrinfo("0.0.0.0", 80)[0][-1]
server = socket.socket()
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(addr)
server.listen(1)

print("HTTP-palvelin käynnissä!")
print("Avaa selaimessa:", ip)

# HTML-verkkosivu



html = """<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>FoCarin ohjaus</title>
</head>
<body>
    <h1>FoCarin ohjaus</h1>
    <p>DHT22 lämpötila- ja kosteusmittaus</p>

    <button onclick="lahetaTiedot()">Lähetä tiedot</button>

    <p id="tila">Odotetaan painallusta...</p>

    <script>
        function lahetaTiedot() {
            document.getElementById("tila").innerText =
                "Lähetetään mittausarvoja...";

            fetch("/mittaus")
                .then(response => response.text())
                .then(data => {
                    document.getElementById("tila").innerText = data;
                })
                .catch(error => {
                    document.getElementById("tila").innerText =
                        "Virhe: " + error;
                });
        }
    </script>
</body>
</html>
"""

while True:
    conn, addr = server.accept()
    print("Yhteys:", addr)

    try:
        request = conn.recv(1024).decode()
        print("Pyyntö:", request)

        if "GET /mittaus " in request:

            print("Mittauspainiketta painettu!")

            sensor.measure()

            lampotila = sensor.temperature()
            kosteus = sensor.humidity()

            print("Lämpötila:", lampotila, "°C")
            print("Kosteus:", kosteus, "%")

            client.publish(
                b"HAMK/Fo/DHT22/2606338/lampotila",
                str(lampotila).encode()
            )

            client.publish(
                b"HAMK/Fo/DHT22/2606338/kosteus",
                str(kosteus).encode()
            )

            print("MQTT-viestit lähetetty!")

            led.on()
            time.sleep(2)
            led.off()

            vastaus = (
                "Mittaus onnistui! Lämpötila: {} °C, "
                "kosteus: {} %"
            ).format(lampotila, kosteus)

            content_type = "text/plain"

        else:
            vastaus = html
            content_type = "text/html"

        response = (
            "HTTP/1.1 200 OK\r\n"
            "Content-Type: " + content_type + "; charset=utf-8\r\n"
            "Content-Length: " + str(len(vastaus.encode())) + "\r\n"
            "Connection: close\r\n"
            "\r\n"
        ).encode() + vastaus.encode()

        conn.sendall(response)

    except (OSError, RuntimeError) as virhe:
        print("Virhe:", virhe)

    finally:
        conn.close()

