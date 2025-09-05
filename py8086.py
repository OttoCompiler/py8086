#!/usr/bin/env python3
import sys
import shlex


def parse_int(s):
    s = s.strip()
    if s.lower().endswith("h"):
        return int(s[:-1], 16)
    if s.lower().endswith("b"):
        return int(s[:-1], 2)
    if (s.startswith('"') and s.endswith('"')) or (s.startswith("'") and s.endswith("'")):
        return [ord(c) for c in s[1:-1]]
    try:
        return int(s, 10)
    except ValueError:
        return None


class CPU8086:
    def __init__(self):
        self.registers = {
            "AX": 0, "BX": 0, "CX": 0, "DX": 0,
            "SP": 0xFFFE, "BP": 0, "SI": 0, "DI": 0,
            "IP": 0,
        }
        self.flags = {"ZF": 0, "CF": 0}
        self.memory = [0] * 0x10000
        self.instructions = []
        self.labels = {}

    def load_asm(self, lines):
        addr = 0
        for raw in lines:
            line = raw.strip()
            if not line or line.startswith(";"):
                continue
            parts = shlex.split(line, posix=False)
            if not parts:
                continue
            op = parts[0].upper()
            if len(parts) > 1 and parts[1].upper() == "DB":
                label = parts[0]
                self.labels[label] = addr
                op = "DB"
                parts = parts[1:]
            elif line.endswith(":"):
                label = parts[0][:-1]
                self.labels[label] = addr
                continue
            if op == "DB":
                values = []
                for p in parts[1:]:
                    p = p.strip().rstrip(",")
                    if not p:
                        continue
                    v = parse_int(p)
                    if isinstance(v, list):
                        values.extend(v)
                    elif isinstance(v, int):
                        values.append(v)
                    elif v is None:
                        raise TypeError(f"Invalid DB operand (unresolved): {p!r}")
                    else:
                        raise TypeError(f"Invalid DB operand type: {p!r}")
                for b in values:
                    if not isinstance(b, int):
                        raise TypeError(f"DB produced non-int value: {b!r}")
                    self.memory[addr] = b & 0xFF
                    addr += 1
                continue
            clean_parts = [parts[0]] + [p.strip().rstrip(",") for p in parts[1:]]
            self.instructions.append((addr, clean_parts))
            addr += 1

    def step(self):
        if self.registers["IP"] >= len(self.instructions):
            return False
        addr, parts = self.instructions[self.registers["IP"]]
        self.registers["IP"] += 1
        op = parts[0].upper()
        args = parts[1:]
        if op == "MOV":
            dst, src = args
            val = self.get_value(src)
            self.set_value(dst, val)
        elif op == "ADD":
            dst, src = args
            val = self.get_value(dst) + self.get_value(src)
            self.set_value(dst, val)
        elif op == "INT":
            num = self.get_value(args[0])
            self.software_interrupt(num)
        else:
            raise ValueError(f"Unknown instruction: {parts}")
        return True

    def run(self, max_steps=1000):
        steps = 0
        while steps < max_steps and self.step():
            steps += 1

    def get_value(self, operand):
        if operand.upper() in self.registers:
            return self.registers[operand.upper()]
        elif operand in self.labels:
            return self.labels[operand]
        else:
            v = parse_int(operand)
            if isinstance(v, list):
                raise ValueError("Unexpected string where int expected")
            if v is None:
                raise ValueError(f"Unresolved operand: {operand}")
            return v

    def set_value(self, operand, value):
        if operand.upper() in self.registers:
            self.registers[operand.upper()] = value & 0xFFFF
        else:
            raise ValueError(f"Invalid destination: {operand}")

    def software_interrupt(self, num):
        if num == 0x21:
            ah = (self.registers["AX"] >> 8) & 0xFF
            if ah == 0x09:
                addr = self.registers["DX"]
                s = ""
                while self.memory[addr] != ord("$"):
                    s += chr(self.memory[addr])
                    addr += 1
                print(s)
        else:
            print(f"Unhandled interrupt {num:02X}")



def run_file(path):
    with open(path) as f:
        src = f.readlines()
    cpu = CPU8086()
    cpu.load_asm(src)
    cpu.run()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: py8086.py program.asm")
        sys.exit(1)
    run_file(sys.argv[1])
