"""A neural network that learns, without any library.

The idea: every calculation remembers what it was made from. From the final
error we walk back through the calculations and ask each number "if you were a
bit bigger, how much would the error change?". Then we nudge each one the other
way, and start again. That walk back is called backpropagation.
"""
import math
import random


class Number:
    def __init__(self, value, made_from=()):
        self.value = value
        self.slope = 0.0  # how much the error changes when this number grows
        self.made_from = made_from  # (parent, how much it counts here)

    def __add__(self, other):
        other = other if isinstance(other, Number) else Number(other)
        return Number(self.value + other.value, ((self, 1), (other, 1)))

    def __mul__(self, other):
        other = other if isinstance(other, Number) else Number(other)
        return Number(self.value * other.value, ((self, other.value), (other, self.value)))

    def tanh(self):
        """Squeezes any number between -1 and 1. Without it, a network can only draw straight lines."""
        t = math.tanh(self.value)
        return Number(t, ((self, 1 - t * t),))

    def backward(self):
        order, seen = [], set()

        def visit(number):
            if number not in seen:
                seen.add(number)
                for parent, _ in number.made_from:
                    visit(parent)
                order.append(number)

        visit(self)
        self.slope = 1.0
        for number in reversed(order):
            for parent, weight in number.made_from:
                parent.slope += weight * number.slope


class Network:
    def __init__(self, *sizes, seed=1):
        rng = random.Random(seed)
        # Each neuron is a list of weights, plus one for the bias.
        self.layers = [[[Number(rng.uniform(-1, 1)) for _ in range(before + 1)] for _ in range(size)]
                       for before, size in zip(sizes, sizes[1:])]
        self.weights = [w for layer in self.layers for neuron in layer for w in neuron]

    def __call__(self, inputs):
        for layer in self.layers:
            outputs = []
            for *weights, bias in layer:
                total = bias
                for weight, x in zip(weights, inputs):
                    total = total + weight * x
                outputs.append(total.tanh())
            inputs = outputs
        return inputs

    def learn(self, examples, rounds=300, step=0.1):
        for _ in range(rounds):
            error = Number(0)
            for inputs, wanted in examples:
                gap = self(inputs)[0] + -wanted
                error = error + gap * gap
            for w in self.weights:
                w.slope = 0.0
            error.backward()
            for w in self.weights:
                w.value -= step * w.slope
        return error.value


if __name__ == "__main__":
    # "One or the other, but not both": impossible with a single neuron.
    xor = [((-1, -1), -1), ((-1, 1), 1), ((1, -1), 1), ((1, 1), -1)]
    network = Network(2, 4, 1)
    print("error after learning:", round(network.learn(xor), 4))
    for inputs, wanted in xor:
        print(inputs, "wanted", wanted, "got", round(network(inputs)[0].value, 2))
