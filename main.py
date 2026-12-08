import dht
import machine
import time
import network
import socket
from umqtt.simple import MQTTClient
from focar import (
    eteenpäin,
    käännyoikealle,
    käännyvasemmalle,
    taaksepäin,
    pysähdy,
)

# Dht22-anturi GPIO21-pinnissä

sensor = dht.DHT22(machine.Pin(21))

led = machine.Pin("LED", machine.Pin.OUT)
led.off()

# WIFI

SSID = "Omahotspot"
PASSWORD = "Jonnes12"

wlan = network.WLAN(network.STA_IF)
wlan.active(True)
wlan.connect(SSID, PASSWORD)

print("Yhdistetään Wi-Fi-verkkoon...")

while not wlan.isconnected():
    time.sleep(1)

ip = wlan.ifconfig()[0]

print("Wi-Fi yhdistetty!")
print("IP-osoite:", ip)

# MQTT

client = None

def mqtt_yhdista():

    global client

    try:
        client = MQTTClient(
            b"picow",
            b"iot.research.hamk.fi",
            port=1883,
            keepalive=300
        )

        client.connect()

        print("MQTT-yhteys muodostettu!")
        return True

    except OSError as virhe:

        print("MQTT-yhteys epäonnistui:", virhe)
        client = None
        return False


# Yritetään muodostaa yhteys
mqtt_yhdista()

# MQTT viestin lähetys

def mqtt_laheta(topic, viesti):

    global client

    # Yritetään yhdistää uudelleen tarvittaessa
    if client is None:

        if not mqtt_yhdista():
            print("MQTT ei käytettävissä. Viestiä ei lähetetty.")
            return

    try:

        client.publish(topic, str(viesti).encode())
        print("MQTT-viesti lähetetty:", topic)

    except OSError as virhe:

        print("MQTT-lähetys epäonnistui:", virhe)
        client = None

# HTML-sivu

html = """<!DOCTYPE html>
<html lang="fi">

<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">

<title>FoCarin ohjaus</title>

<style>

body {
    font-family: Arial;
    text-align: center;
    background: #20252b;
    color: white;
}

h1 {
    margin-top: 25px;
}

button {
    width: 110px;
    height: 75px;
    margin: 6px;
    font-size: 25px;
    border: none;
    border-radius: 12px;
    background: #3498db;
    color: white;
}

button:active {
    background: #1d5f89;
}

.stop {
    background: #e74c3c;
}

.measure {
    background: #27ae60;
    width: 230px;
    height: 55px;
    font-size: 18px;
}

.controls {
    margin-top: 30px;
}

#tila {
    margin-top: 25px;
    font-size: 18px;
}

</style>

</head>

<body>

<h1>FoCarin ohjaus</h1>

<div class="controls">

    <div>
        <button onclick="ohjaa('eteen')">▲</button>
    </div>

    <div>
        <button onclick="ohjaa('vasen')">◀</button>

        <button class="stop"
        onclick="ohjaa('stop')">■</button>

        <button onclick="ohjaa('oikea')">▶</button>
    </div>

    <div>
        <button onclick="ohjaa('taakse')">▼</button>
    </div>

</div>

<hr>

<h2>Anturit</h2>

<button class="measure"
onclick="mittaa()">Mittaa lämpötila ja kosteus</button>

<script>

function ohjaa(suunta) {

    fetch("/ohjaus?suunta=" + suunta)
    .then(response => response.text())
    .then(data => {
        document.getElementById("tila").innerText = data;
    })
    .catch(error => {
        document.getElementById("tila").innerText = error;
    });

}

function mittaa() {

    document.getElementById("tila").innerText =
        "Mitataan...";

    fetch("/mittaus")
    .then(response => response.text())
    .then(data => {
        document.getElementById("tila").innerText = data;
    });

}

</script>

</body>
</html>
"""

# HTTP-palvelin

addr = socket.getaddrinfo("0.0.0.0", 80)[0][-1]

server = socket.socket()

server.setsockopt(
    socket.SOL_SOCKET,
    socket.SO_REUSEADDR,
    1
)

server.bind(addr)
server.listen(5)

print("HTTP-palvelin käynnissä!")
print("Avaa selaimessa: http://" + ip)


# focar ohjaus ja dht22-mittaus


while True:

    conn, addr = server.accept()

    print("Yhteys:", addr)

    try:

        request = conn.recv(1024).decode()

        print("Pyyntö:", request)

        # Focar ohjaus

        if "GET /ohjaus?" in request:

            if "suunta=eteen" in request:
                eteenpäin()
                vastaus = "Auto liikkuu eteenpäin!"

            elif "suunta=taakse" in request:
                taaksepäin()
                vastaus = "Auto liikkuu taaksepäin!"

            elif "suunta=vasen" in request:
                käännyvasemmalle()
                vastaus = "Auto kääntyy vasemmalle!"

            elif "suunta=oikea" in request:
                käännyoikealle()
                vastaus = "Auto kääntyy oikealle!"

            elif "suunta=stop" in request:
                pysähdy()
                vastaus = "Auto pysäytetty!"

            else:
                pysähdy()
                vastaus = "Tuntematon komento!"

            content_type = "text/plain"

        # DHT22-mittaus

        elif "GET /mittaus " in request:

            print("Mittauspainiketta painettu!")

            sensor.measure()

            lampotila = sensor.temperature()
            kosteus = sensor.humidity()

            print("Lämpötila:", lampotila, "°C")
            print("Kosteus:", kosteus, "%")

            mqtt_laheta(
                b"HAMK/Fo/DHT22/2606338/lampotila",
                lampotila
            )

            mqtt_laheta(
                b"HAMK/Fo/DHT22/2606338/kosteus",
                kosteus
            )

            led.on()
            time.sleep(0.5)
            led.off()

            vastaus = (
                "Mittaus onnistui! Lämpötila: {} °C, "
                "kosteus: {} %"
            ).format(lampotila, kosteus)

            content_type = "text/plain"

        # verkkosivu

        else:

            vastaus = html
            content_type = "text/html"

        # HTTP-vastaus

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

        try:
            pysähdy()
        except:
            pass

    finally:

        conn.close()