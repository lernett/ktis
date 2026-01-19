# Фреймворк для описания задач курса КТиСС

Декларативный фреймворк для создания и визуализации математических симуляций на основе теории категорий. Позволяет строить диаграммы с множествами, морфизмами и проверять эквивалентность соотношений с помощью Property-Based Testing.

## Быстрый старт

### Установка

```bash
pip install hypothesis
```

Опционально для статического рендеринга диаграмм:
```bash
brew install graphviz  # macOS
apt install graphviz   # Ubuntu/Debian
```

### Запуск

```bash
# Запуск веб-интерфейса (рекомендуется)
python main.py

# Или явно
python main.py web

# Запуск конкретной задачи в консоли
python main.py run info_promotion
python main.py run info_fake --domain-size 30

# Список доступных задач
python main.py list
```

Веб-интерфейс открывается на http://localhost:8080, где можно:
- Выбрать задачу
- Настроить размер домена и количество итераций
- Запустить симуляцию и просмотреть интерактивную диаграмму
- Увидеть результаты проверки соотношений

---

## Структура проекта

```
wolf2/
├── framework/           # Ядро фреймворка
│   ├── __init__.py     # Экспорт публичного API
│   ├── base.py         # Класс BaseSimulator
│   ├── primitives.py   # DomainSet, Morphism, Enumeration, Entity
│   └── visual.py       # Colors, LineStyle, VisualMeta
├── render/             # Движки рендеринга
│   ├── static.py       # Рендеринг через Graphviz DOT
│   └── web.py          # Интерактивный рендеринг через Cytoscape.js
├── tasks/              # Реализации задач
│   ├── __init__.py     # Реестр задач
│   ├── info_promotion.py
│   ├── info_fake.py
│   └── delivery.py
├── diagram.py          # Структуры данных диаграммы
├── main.py             # Точка входа CLI
├── webapp.py           # Веб-сервер
└── README.md
```

---

## API фреймворка

### Базовые примитивы

#### `Entity(name, **fields)` — Создание класса данных

```python
from framework import Entity

# Определение сущности с типизированными полями
Page = Entity('Page', url=int, is_bugged=False)
Gain = Entity('Gain', id=int, is_hyped=False, original_url=None)

# Использование
page = Page(url=42, is_bugged=True)
```

- Первый позиционный аргумент — имя класса
- `field=type` — обязательное поле
- `field=default_value` — опциональное поле со значением по умолчанию

#### `Domain(...)` — Создание множества

```python
from framework import Domain

# Размер из domain_size симулятора
U = Domain()

# Явный размер
U = Domain(size=30)


# Из существующего множества
U = Domain({1, 2, 3, 4, 5})
```

#### `Event(...)` — Создание абстрактного узла 

```python
from framework import Event, Colors

# События — узлы диаграммы без элементов
# Используются для визуализации структуры (например, события в процессе)
order = Event(layer=0, column=0, color=Colors.BLUE)
supply = Event(layer=1, column=0)
```

#### Методы `DomainSet`

```python
# Преобразование 
P = U.map_to(Page, url=identity)

# Создание подмножества с изменёнными свойствами
P_minus = P.with_property(is_bugged=False)  # P⁻
P_plus = P.with_property(is_bugged=True)    # P⁺

# Фильтрация по условию
P_bugged = P.where(is_bugged=True)


P_evolved = P.evolved()  # P_f
```

#### `Morphism(...)` — Создание морфизма/функции

Три паттерна создания:

```python
from framework import Morphism, VisualMeta, LineStyle, Colors

# 1. Морфизм изменения свойств
bug = Morphism(P_minus, P_plus, is_bugged=True)

# 2. Морфизм преобразования типа
h = Morphism(U, P, to=Page, url=identity)

# 3. Lambda-морфизм
f = Morphism(lambda x: x * 2, "f", source=A, target=B)

# С визуальными метаданными
bug = Morphism(P_minus, P_plus, is_bugged=True,
               meta=VisualMeta(color=Colors.RED, line_style=LineStyle.DASHED))
```

#### `Enumeration(...)` — Создание перечисления/отображения

```python
from framework import Enumeration

# Автогенерируемое отображение 
u = Enumeration(A, U)

# Случайное отображение
u = Enumeration(A, U, strategy="random")

# Явное отображение
u = Enumeration(A, U, mapping={1: 'a', 2: 'b', 3: 'c'})
```

### Композиция

Используйте оператор `@` для композиции морфизмов/перечислений:

```python
# bug ∘ s ∘ u ∘ f
bug_s_u_f = self.bug @ self.s @ self.u @ self.f

# harm⁺ ∘ hype⁺ ∘ hit ∘ s ∘ u ∘ f
result = self.harm_plus @ self.hype_plus @ self.hit @ self.s @ self.u @ self.f
```

### Визуальные метаданные

```python
from framework import VisualMeta, LineStyle, ArrowCurve, Colors

meta = VisualMeta(
    color=Colors.RED,             # Цвет стрелки/узла
    line_style=LineStyle.DASHED,  # SOLID, DASHED, DOTTED
    curve=ArrowCurve.STRAIGHT,    # STRAIGHT, BEND_LEFT, BEND_RIGHT
    hidden=False                  # Скрыть с диаграммы
)

# Предопределённые цвета
Colors.BLUE    # "#0000FF" — эвольвента
Colors.ORANGE  # "#CC7000" — эволюция/включения

Colors.BLACK   # "#000000" — по умолчанию
Colors.GRAY    # "#666666" — композиции
```

---

## Создание новой задачи

### 1. Создайте файл задачи

Создайте `tasks/my_task.py`:

```python
"""Описание моей задачи."""
from framework import (
    BaseSimulator, Domain, Entity, Enumeration, Morphism,
    VisualMeta, LineStyle, Colors, identity
)

# Определение сущностей
MyEntity = Entity('MyEntity', id=int, flag=False)


class MyTaskSimulator(BaseSimulator):
    """Симулятор моей задачи."""
    
    # Конфигурация на уровне класса
    domain_size = 20           # Размер домена по умолчанию
    use_evolute = True         
    use_grid_layout = False    # Использовать явные позиции сетки

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        
        # Определение множеств
        self.X = Domain()
        self.Y = self.X.map_to(MyEntity, id=identity)
        self.Y_minus = self.Y.with_property(flag=False)
        self.Y_plus = self.Y.with_property(flag=True)
        
        # Определение морфизмов
        self.u = Enumeration(self.A, self.X)
        self.h = Morphism(self.X, self.Y, to=MyEntity, id=identity)
        self.change = Morphism(self.Y_minus, self.Y_plus, flag=True,
                               meta=VisualMeta(color=Colors.RED))

    def simulate(self, iterations: int = 1):
        """Проверка соотношений эквивалентности."""
        # Построение композиций
        comp1 = self.change @ self.h @ self.u @ self.f
        comp2 = ...
        
        # Проверка уравнений (автоматически регистрируется для легенды диаграммы)
        cond1 = self.check(comp1, comp2, description="change ∘ h ∘ u ∘ f = ...")
        
        return cond1  


```

### 2. Зарегистрируйте в реестре задач

Отредактируйте `tasks/__init__.py`:

```python
from .my_task import MyTaskSimulator

TASKS = {
    # ... существующие задачи ...
    'my_task': {
        'name': 'Моя задача',
        'class': MyTaskSimulator,
        'description': 'Описание того, что моделирует эта задача',
    },
}
```

### 3. Запустите вашу задачу

```bash
python main.py run my_task
python main.py web  # Посмотреть в браузере
```

---

## Конфигурация BaseSimulator

### Атрибуты класса

```python
class MySimulator(BaseSimulator):
    domain_size: int = 20       # Размер генерируемых доменов
    evolute_size: int = None    # Размер A, B (по умолчанию = domain_size)
    use_evolute: bool = True    
    use_grid_layout: bool = False  # Использовать явное позиционирование layer/column
```

### Ключевые методы

```python
# Проверить уравнение и зарегистрировать для легенды
self.check(left, right, domain=self.B, description="a = b")

# Построить объект диаграммы
diagram = self.build_diagram()

# Рендерить в статическое изображение (требуется Graphviz)
self.render(output_path="my_diagram", format="png")

# Рендерить интерактивный HTML
self.render_web(output_path="my_diagram", open_browser=True)

# Получить данные диаграммы для веб API
data = self.get_diagram_data()
```

---

## Позиционирование на диаграмме

### Автоматический layout (по умолчанию)

Установите `use_grid_layout = False`. Узлы позиционируются автоматически на основе топологии графа.

### Grid layout

Установите `use_grid_layout = True` и укажите `layer` и `column` для каждого узла:

```python
class DeliverySimulator(BaseSimulator):
    use_grid_layout = True

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        
        # Узлы событий (левая колонка)
        self.order = Event(layer=0, column=0)
        self.supply = Event(layer=1, column=0)
        
        # Узлы множеств (средняя колонка)
        self.Ordered = Domain()
        self.Ordered.layer = 0
        self.Ordered.column = 1
```

- `layer` — Индекс строки (0 = верх)
- `column` — Индекс колонки (0 = лево)

---

## Рендеринг

### Интерактивный веб (рекомендуется)

```python
sim.render_web("output", open_browser=True)
```

Возможности:
- Перетаскивание узлов
- Зум/панорама
- Легенда с уравнениями

### Статическое изображение (Graphviz)

```python
sim.render("output", format="png")  # PNG
sim.render("output", format="svg")  # SVG
sim.render("output", format="pdf")  # PDF
```

---

## Property-Based Testing

Уравнения проверяются с помощью [Hypothesis](https://hypothesis.readthedocs.io/) PBT:

```python
# Выбирает случайные элементы из домена и проверяет равенство
self.check(composition1, composition2, domain=self.B)
```

Каждый вызов `check()`:
1. Генерирует случайные тестовые случаи из домена
2. Вычисляет обе композиции
3. Проверяет равенство
4. Регистрирует результат для легенды диаграммы

