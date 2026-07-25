from classifier import classify_text, display_language

samples = [
    ("python func", '''def suma(a, b):
    return a + b

print(suma(2, 3))'''),
    ("python shell/repl", '''>>> x = [1, 2, 3]
>>> sum(x)
6'''),
    ("shell sudo", "sudo apt update && sudo apt upgrade -y"),
    ("shell simple flags", "ls -la /home/lautaro/Documentos"),
    ("shell bare ls (ambiguo, sin señal)", "ls"),
    ("shell pipe", "cat archivo.txt | grep error | wc -l"),
    ("java class", '''public class Main {
    public static void main(String[] args) {
        System.out.println("Hola mundo");
    }
}'''),
    ("javascript", '''function saludar(nombre) {
    console.log(`Hola, ${nombre}!`);
}
const x = saludar("Lautaro");'''),
    ("html", '''<!DOCTYPE html>
<html>
<head><title>Test</title></head>
<body><h1>Hola</h1></body>
</html>'''),
    ("sql", "SELECT nombre, edad FROM usuarios WHERE edad > 18 ORDER BY nombre;"),
    ("enunciado español (find como palabra suelta)", "Encontrar el máximo valor dentro de un arreglo de enteros usando recursividad."),
    ("enunciado español con 'find' en ingles mezclado", "Escribir una función que permita find the maximum value en una lista de enteros."),
    ("enunciado largo tipo TP", '''Dada una lista enlazada simple de enteros, implementar un método que
determine si la lista contiene un ciclo. La solución debe tener complejidad
O(n) en tiempo y O(1) en espacio adicional. Justificar la elección del
algoritmo utilizado y su complejidad.'''),
    ("prosa corta ambigua", "Buenas, después te paso el resto"),
    ("json", '{"nombre": "Lautaro", "carrera": "Programación", "materias": ["POO", "BD2"]}'),
]

for label, text in samples:
    cat, lang = classify_text(text)
    print(f"{label!r:55} -> categoria={cat:10} lenguaje={display_language(lang)}")
