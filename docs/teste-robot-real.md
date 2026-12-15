# Teste no robÃ´ real

Execute na raiz do projeto, no Raspberry Pi com a cÃ¢mera USB conectada.
Use o ambiente Python do robÃ´ com `gpiozero`, `lgpio`, NumPy e OpenCV instalados.
Para mostrar janelas, use OpenCV com interface grÃ¡fica, nÃ£o a versÃ£o headless.

## Motores

Coloque o robÃ´ num suporte, com as rodas sem tocar no chÃ£o, antes do teste.

```sh
python3 -m tests.hardware.hardware_test motors
```

O teste aciona esquerda, direita e ambas as rodas, durante um segundo por etapa,
com uma pausa entre elas. Confira o lado indicado e o sentido de avanÃ§o.
O comando usa o mapeamento atual de `motors.py`, que cruza as velocidades entre
os dois objetos GPIO; este teste permite conferir se isso corresponde Ã  montagem.
NÃ£o altera esse mapeamento automaticamente.

Para ajustar velocidade e duraÃ§Ã£o de cada etapa:

```sh
python3 -m tests.hardware.hardware_test motors --speed 0.20 --motor-duration 2
```

## DetecÃ§Ã£o da linha

```sh
python3 -m tests.hardware.hardware_test line --line-duration 30
```

Este modo nÃ£o ativa os motores. Mova uma linha preta sobre fundo branco diante
da cÃ¢mera, na parte inferior da imagem. O terminal deve indicar erro prÃ³ximo de
zero no centro, negativo Ã  esquerda, positivo Ã  direita e `LIGNE PERDUE` quando
a linha sair da Ã¡rea de detecÃ§Ã£o. As imagens mais recentes sÃ£o salvas a cada
segundo em `debug_hardware/camera.jpg`, `detection.jpg` e `mask.png`.
O total de imagens com linha Ã© informativo, nÃ£o um veredito automÃ¡tico do teste.

Com monitor conectado ao robÃ´:

```sh
python3 -m tests.hardware.hardware_test line --camera 0 --show
```

Use `q` para encerrar as janelas ou `Ctrl+C` para interromper qualquer teste.

## Ambos em sequÃªncia

```sh
python3 -m tests.hardware.hardware_test all
```

Primeiro testa os motores; depois, com os motores parados, testa a cÃ¢mera.
NÃ£o executa seguimento autÃ´nomo. Os GPIO usados sÃ£o BCM 17 (enable),
22/23 e 27/18 (motores), conforme `robot/navigation/motors.py`.

