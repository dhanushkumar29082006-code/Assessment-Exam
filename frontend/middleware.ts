import { NextResponse, type NextRequest } from 'next/server';

const facultyOnly = ['/faculty', '/upload', '/analytics'];
const studentOnly = ['/student', '/exams'];
const adminOnly = ['/admin'];

export function middleware(request: NextRequest) {
  const role = request.cookies.get('athena_role')?.value;
  const path = request.nextUrl.pathname;

  if (role === 'STUDENT' && [...facultyOnly, ...adminOnly].some((route) => path.startsWith(route))) {
    return NextResponse.redirect(new URL('/student', request.url));
  }

  if (role === 'FACULTY_ADMIN' && [...studentOnly, ...adminOnly].some((route) => path.startsWith(route))) {
    return NextResponse.redirect(new URL('/faculty', request.url));
  }

  if (role === 'ADMIN' && [...studentOnly, ...facultyOnly].some((route) => path.startsWith(route))) {
    return NextResponse.redirect(new URL('/admin', request.url));
  }

  return NextResponse.next();
}

export const config = {
  matcher: ['/admin/:path*', '/faculty/:path*', '/upload/:path*', '/analytics/:path*', '/student/:path*', '/exams/:path*'],
};
