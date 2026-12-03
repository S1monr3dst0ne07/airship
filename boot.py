
import sys

LOAD_ADDR = 0x400000

output = []
def emit8(x) : output.append(x & 255)
def emit16(x): emit8 (x); emit8 (x >> 8 )
def emit32(x): emit16(x); emit16(x >> 16)
def addr()   : return len(output) + LOAD_ADDR + 120
	



locals = {}
def local_alloc(name):
	if name not in locals:
		# push qword 0
		emit8(0x6a)
		emit8(0x00)
		locals[name] = (len(locals) + 1) * 8
	return locals[name]

def local_lookup(name):
	if name not in locals:
		print(f"Undefined variable: {name}")
		sys.exit(1)
	return locals[name]


def compile_expr(s):
	while True:
		tok = s.pop()
		if tok == ';': break

		if tok.isdigit():
			# push imm32
			emit8(0x68)
			emit32(int(tok))

		elif tok in ('+', '-', '==', '!='):
			# pop rbx
			# pop rax
			emit8(0x58 + 3)
			emit8(0x58 + 0)

			match tok:
				case '+': emit8(0x48); emit8(0x01); emit8(0xf0)

			# push rax
			emit8(0x50 + 0)

		else:
			# push [rbp - vaddr]
			vaddr = local_lookup(tok)
			emit8 (0xff)
			emit8 (0xb5)
			emit32((1 << 32) - vaddr)


def compile_put(s):
	# need to alloc before expr pushes
	vaddr = local_alloc(s.pop())

	assert s.pop() == '='
	compile_expr(s)

	# pop [rbp - vaddr]
	emit8 (0x8f)
	emit8 (0x85)
	emit32((1 << 32) - vaddr)

def compile_while(s):
	again = addr()
	compile_expr(s)

	# pop rax
	# test rax, rax
	# jz done
	emit8(0x58)
	emit8(0x48); emit8(0x85); emit8(0xc0)
	emit8(0x0f); emit8(0x84); 
	done_patch = addr(); emit32(0)

	compile_block(s)


def compile_stmt(s):
	match s.pop():
		case 'put'  : compile_put(s)
		case 'while': compile_while(s)
		case 'do'   : compile_expr(s); emit8(0x58);

		case x: print(x)

def compile_block(s):
	assert s.pop() == '{'
	while s.peek() != '}':
		compile_stmt(s)
	assert s.pop() == '}'

def compile_fn(s):
	name = s.pop()

	params = []
	while s.peek() != '{':
		params.append(s.pop())

	compile_block(s)

def compile(toks):
	stream = lambda: None
	stream.pop  = lambda: toks.pop(0)
	stream.peek = lambda: toks[0]

	while toks: 
		compile_fn(stream)


def elf_header():
	c = lambda x, n: list(int.to_bytes(x, n, 'big'))
	global output; output += [
*c(0x7f45_4c46_0201_0100_0000_0000_0000_0000, 0x10),
*c(0x0200_3e00_0100_0000_7800_4000_0000_0000, 0x10),
*c(0x4000_0000_0000_0000_0000_0000_0000_0000, 0x10),
*c(0x0000_0000_4000_3800_0100_0000_0000_0000, 0x10),
*c(0x0100_0000_0700_0000_0000_0000_0000_0000, 0x10),
*c(0x0000_4000_0000_0000_0000_4000_0000_0000, 0x10),
*c(0x0000_0000_0000_0000_0000_0000_0000_0000, 0x10),
*c(0x0010_0000_0000_0000                    , 0x08),
	]


def main():
	with open(sys.argv[1], 'r') as f:
		src = f.read()

	toks = src.split()
	elf_header()
	compile(toks)

	with open("a.out", "wb") as f:
		f.write(bytes(output))


main()
