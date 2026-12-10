// RILEY ESP32 edition - hardware test: OLED eyes that blink and widen when the mic hears sound.
// Board: "ESP32 Dev Module".  Libraries: Adafruit SSD1306 + Adafruit GFX (Library Manager).
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

const int PIN_SDA = 21, PIN_SCL = 22, PIN_MIC = 34;   // GPIO34 = ADC1, input only
Adafruit_SSD1306 oled(128, 64, &Wire, -1);

int micLevel() {                       // peak-to-peak over 20 ms
  int lo = 4095, hi = 0;
  unsigned long t = millis();
  while (millis() - t < 20) {
    int v = analogRead(PIN_MIC);
    lo = min(lo, v); hi = max(hi, v);
  }
  return hi - lo;
}

void drawEyes(int h, int lookX) {
  oled.clearDisplay();
  for (int cx : {36, 92}) {
    int x = cx + lookX;
    oled.fillRoundRect(x - 16, 32 - h / 2, 32, max(h, 3), min(10, h / 2), SSD1306_WHITE);
  }
  oled.display();
}

void setup() {
  Serial.begin(115200);
  Wire.begin(PIN_SDA, PIN_SCL);
  if (!oled.begin(SSD1306_SWITCHCAPVCC, 0x3C)) {       // try 0x3D if nothing shows
    Serial.println("OLED not found - check wiring / address");
  }
  analogSetPinAttenuation(PIN_MIC, ADC_11db);
}

void loop() {
  static unsigned long nextBlink = 3000;
  static int lookX = 0;
  int lvl = micLevel();
  Serial.println(lvl);                                 // open Serial Plotter to tune the MAX4466 gain pot
  int h = map(constrain(lvl, 50, 1500), 50, 1500, 30, 50);
  if (millis() > nextBlink) {                          // blink
    for (int k : {20, 8, 3, 8, 20}) { drawEyes(k, lookX); delay(25); }
    nextBlink = millis() + random(2000, 6000);
    lookX = random(-8, 9);
  }
  drawEyes(h, lookX);
}
